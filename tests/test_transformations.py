import unittest

import numpy as np

from src.features.transformations import inverse_forecast, transform


class TransformationTests(unittest.TestCase):
    def test_log1p_round_trip_preserves_fractional_zeros(self):
        values = np.array([0.0, 1.5, 9.25])
        transformed, metadata = transform(values, "log1p")
        np.testing.assert_allclose(inverse_forecast(transformed, metadata), values)

    def test_first_difference_forecast_inversion_uses_last_anchor(self):
        history = np.array([4.0, 7.0, 8.0])
        _, metadata = transform(history, "first_difference")
        restored = inverse_forecast(np.array([2.0, -1.0, 3.0]), metadata)
        np.testing.assert_allclose(restored, [10.0, 9.0, 12.0])

    def test_seasonal_difference_inverts_recursively(self):
        history = np.arange(1.0, 15.0)
        future = np.arange(15.0, 25.0)
        _, metadata = transform(history, "seasonal_difference_7")
        combined = np.concatenate([history, future])
        differences = combined[len(history):] - combined[len(history) - 7:-7]
        np.testing.assert_allclose(inverse_forecast(differences, metadata), future)

    def test_negative_sales_are_rejected(self):
        with self.assertRaises(ValueError):
            transform(np.array([1.0, -1.0]), "log1p")


if __name__ == "__main__":
    unittest.main()
