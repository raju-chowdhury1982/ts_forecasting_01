import unittest

import pandas as pd

from src.analysis.profile_temporal import calendar_autocorrelation, describe, robust_outlier_dates


class TemporalUtilityTests(unittest.TestCase):
    def test_describe_preserves_fractional_and_zero_values(self):
        result = describe(pd.Series([0.0, 1.5, 2.5]))
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["zero_count"], 1)
        self.assertEqual(result["median"], 1.5)

    def test_calendar_autocorrelation_respects_missing_dates(self):
        index = pd.date_range("2020-01-01", periods=8)
        values = pd.Series([1.0, 2.0, None, 4.0, 5.0, 6.0, 7.0, 8.0], index=index)
        self.assertIsNotNone(calendar_autocorrelation(values, 1))

    def test_outlier_detection_does_not_modify_values(self):
        index = pd.date_range("2020-01-01", periods=6)
        values = pd.Series([10.0, 11.0, 9.0, 10.0, 12.0, 100000.0], index=index)
        original = values.copy()
        self.assertIn("2020-01-06", robust_outlier_dates(values))
        pd.testing.assert_series_equal(values, original)


if __name__ == "__main__":
    unittest.main()
