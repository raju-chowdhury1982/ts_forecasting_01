import unittest

import numpy as np

from src.evaluation.backtest_models import rmsle


class BacktestUtilityTests(unittest.TestCase):
    def test_rmsle_is_zero_for_exact_fractional_forecast(self):
        values = np.array([0.0, 1.5, 10.25])
        self.assertEqual(rmsle(values, values), 0.0)

    def test_rmsle_clips_negative_predictions(self):
        self.assertEqual(rmsle(np.array([0.0]), np.array([-10.0])), 0.0)


if __name__ == "__main__":
    unittest.main()
