import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.data.validate_store_sales import missing_summary, sha256_file


class ValidationUtilityTests(unittest.TestCase):
    def test_missing_summary_reports_count_and_percentage(self):
        frame = pd.DataFrame({"x": [1.0, None, 3.0], "y": [1, 2, 3]})
        result = missing_summary(frame)
        self.assertEqual(result["x"]["count"], 1)
        self.assertEqual(result["x"]["percentage"], 33.3333)
        self.assertEqual(result["y"]["count"], 0)

    def test_sha256_is_deterministic(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.txt"
            path.write_text("store-sales", encoding="utf-8")
            self.assertEqual(sha256_file(path), sha256_file(path))


if __name__ == "__main__":
    unittest.main()
