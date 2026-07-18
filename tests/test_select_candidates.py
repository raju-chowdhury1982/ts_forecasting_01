import copy
import json
import unittest
from pathlib import Path

from src.models.select_candidates import validate_catalog


class CandidateCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads(Path("configs/model_candidates.json").read_text(encoding="utf-8"))

    def test_repository_catalog_passes_contract(self):
        self.assertEqual(validate_catalog(self.catalog), [])

    def test_duplicate_candidate_ids_are_rejected(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["retained"][1]["candidate_id"] = catalog["retained"][0]["candidate_id"]
        self.assertIn("candidate_id values must be unique", validate_catalog(catalog))

    def test_missing_evidence_is_rejected(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["retained"][0]["evidence"] = []
        self.assertTrue(any("must cite evidence" in error for error in validate_catalog(catalog)))

    def test_wrong_horizon_is_rejected(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["forecast_horizon_days"] = 7
        self.assertTrue(any("horizon" in error for error in validate_catalog(catalog)))


if __name__ == "__main__":
    unittest.main()
