import unittest

import pandas as pd

from src.models.baselines import seasonal_naive_7, seasonal_weekday_median, tsb_forecast, zero_forecast


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.origin = pd.Timestamp("2020-01-28")
        dates = pd.date_range("2020-01-01", self.origin)
        self.history = pd.DataFrame({"date": dates, "store_nbr": 1, "family": "A", "sales": range(1, 29)})
        self.future = pd.DataFrame({"date": pd.date_range("2020-01-29", periods=16), "store_nbr": 1, "family": "A"})

    def test_zero_forecast(self):
        self.assertTrue((zero_forecast(self.history, self.future, self.origin) == 0).all())

    def test_seasonal_naive_recurses_after_first_week(self):
        forecast = seasonal_naive_7(self.history, self.future, self.origin)
        self.assertEqual(forecast.iloc[0], 22)
        self.assertEqual(forecast.iloc[7], forecast.iloc[0])

    def test_weekday_median_uses_only_origin_history(self):
        forecast = seasonal_weekday_median(self.history, self.future, self.origin)
        self.assertEqual(forecast.iloc[0], 11.5)
        self.assertEqual(forecast.iloc[7], 11.5)

    def test_tsb_is_nonnegative_and_constant_multi_step(self):
        forecast = tsb_forecast(self.history, self.future, self.origin)
        self.assertTrue((forecast >= 0).all())
        self.assertEqual(forecast.nunique(), 1)

    def test_future_history_is_rejected(self):
        contaminated = pd.concat([self.history, pd.DataFrame({"date": ["2020-01-29"], "store_nbr": [1], "family": ["A"], "sales": [999]})])
        contaminated["date"] = pd.to_datetime(contaminated["date"])
        with self.assertRaises(ValueError):
            seasonal_naive_7(contaminated, self.future, self.origin)


if __name__ == "__main__":
    unittest.main()
