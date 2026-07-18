import unittest

import numpy as np
import pandas as pd

from src.analysis.test_assumptions import intervention_test, stationarity_tests, weekly_seasonality_test


class Phase4DiagnosticTests(unittest.TestCase):
    def test_stationarity_tests_identify_stationary_noise(self):
        rng = np.random.default_rng(20260718)
        values = pd.Series(rng.normal(size=600))
        result = stationarity_tests(values, "seeded noise")
        self.assertTrue(result["adf"]["reject_at_0_05"])
        self.assertFalse(result["kpss"]["reject_at_0_05"])

    def test_weekly_test_detects_material_weekday_pattern(self):
        index = pd.date_range("2018-01-01", periods=730)
        values = pd.Series(8.0 + 0.4 * (index.dayofweek == 5) + 0.7 * (index.dayofweek == 6), index=index)
        result = weekly_seasonality_test(values)
        self.assertTrue(result["reject_at_0_05"])
        self.assertGreater(result["partial_r_squared"], 0.01)

    def test_intervention_reports_positive_level_change(self):
        index = pd.date_range("2020-01-01", periods=240)
        event = pd.Timestamp("2020-05-01")
        values = pd.Series(7.0 + 0.5 * (index >= event), index=index)
        result = intervention_test(values, event, 56)
        self.assertGreater(result["estimated_level_change_percentage"], 0)
        self.assertTrue(result["reject_no_level_change_at_0_05"])


if __name__ == "__main__":
    unittest.main()
