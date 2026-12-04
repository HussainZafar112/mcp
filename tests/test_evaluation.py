import json
import unittest
from pathlib import Path

from scripts.evaluate_host import matches


ROOT = Path(__file__).resolve().parents[1]


class EvaluationTests(unittest.TestCase):
    def test_dataset_has_at_least_twenty_host_cases_and_qa_provenance(self):
        cases = json.loads((ROOT / "evaluations" / "cases.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(cases), 20)
        qa_cases = [case for case in cases if "qa_id" in case]
        self.assertGreaterEqual(len(qa_cases), 10)
        self.assertTrue(all("qa_gold" in case for case in qa_cases))

    def test_evaluation_comparisons(self):
        self.assertTrue(matches(7, 7))
        self.assertTrue(matches("FAILURE", "SUCCESS", "not_equals"))
        self.assertTrue(matches(3, 0, "gt"))
        self.assertTrue(matches("2026-07-30T05:05:20.290+05:00", "2026-07-30T00:05:20.29Z", "datetime"))
        self.assertTrue(matches([1, 2, 3, 4], 4, "length_equals"))
        self.assertFalse(matches([1, 2, 3], 4, "length_equals"))


if __name__ == "__main__":
    unittest.main()
