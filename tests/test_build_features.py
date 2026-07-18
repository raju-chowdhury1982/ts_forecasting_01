import unittest

import numpy as np
import pandas as pd

from src.features.build_features import build_features, scoped_holiday_features


class FeatureBuilderTests(unittest.TestCase):
    def setUp(self):
        self.origin = pd.Timestamp("2020-02-09")
        dates = pd.date_range("2019-01-01", self.origin)
        self.history = pd.DataFrame({
            "date": dates, "store_nbr": 1, "family": "A",
            "sales": np.arange(len(dates), dtype=float),
        })
        future = pd.date_range(self.origin + pd.Timedelta(days=1), periods=16)
        self.prediction = pd.DataFrame({"date": future, "store_nbr": 1, "family": "A", "onpromotion": np.arange(16)})
        self.stores = pd.DataFrame({"store_nbr": [1], "city": ["Quito"], "state": ["Pichincha"], "type": ["D"], "cluster": [1]})
        self.transactions = pd.DataFrame({"date": dates, "store_nbr": 1, "transactions": np.arange(len(dates)) + 100})
        self.oil = pd.DataFrame({"date": dates, "dcoilwtico": np.arange(len(dates), dtype=float) + 50})
        self.holidays = pd.DataFrame(columns=["date", "type", "locale", "locale_name", "description", "transferred"])

    def build(self, prediction=None):
        return build_features(self.history, prediction if prediction is not None else self.prediction, self.stores, self.transactions, self.oil, self.holidays, self.origin)

    def test_horizon_16_sales_lag_never_crosses_origin(self):
        features = self.build()
        expected_dates = features["date"] - pd.Timedelta(days=16)
        lookup = self.history.set_index("date")["sales"]
        np.testing.assert_allclose(features["sales_lag_16"], expected_dates.map(lookup))
        self.assertLessEqual(expected_dates.max(), self.origin)

    def test_prediction_target_column_cannot_change_features(self):
        first = self.prediction.assign(sales=1.0)
        second = self.prediction.assign(sales=999999.0)
        pd.testing.assert_frame_equal(self.build(first), self.build(second))

    def test_rolling_window_ends_sixteen_days_before_target(self):
        features = self.build()
        first_source = features.iloc[0]["date"] - pd.Timedelta(days=16)
        expected = self.history.set_index("date").loc[:first_source, "sales"].tail(7).mean()
        self.assertEqual(features.iloc[0]["sales_rolling_mean_7_shift_16"], expected)

    def test_future_history_is_rejected(self):
        contaminated = pd.concat([self.history, pd.DataFrame({"date": [self.origin + pd.Timedelta(days=1)], "store_nbr": [1], "family": ["A"], "sales": [1.0]})])
        with self.assertRaises(ValueError):
            build_features(contaminated, self.prediction, self.stores, self.transactions, self.oil, self.holidays, self.origin)

    def test_holidays_are_scoped_and_transferred_original_is_excluded(self):
        date = self.prediction.iloc[0]["date"]
        stores = pd.DataFrame({"store_nbr": [1, 2], "city": ["Quito", "Cuenca"], "state": ["Pichincha", "Azuay"]})
        prediction = pd.DataFrame({"date": [date, date], "store_nbr": [1, 2]})
        holidays = pd.DataFrame({
            "date": [date, date, date], "type": ["Holiday", "Holiday", "Holiday"],
            "locale": ["National", "Local", "Regional"], "locale_name": ["Ecuador", "Quito", "Azuay"],
            "description": ["N", "L", "R"], "transferred": [False, False, True],
        })
        result = scoped_holiday_features(prediction, stores, holidays).set_index("store_nbr")
        self.assertEqual(result.loc[1, "event_count"], 2)
        self.assertEqual(result.loc[2, "event_count"], 1)


if __name__ == "__main__":
    unittest.main()
