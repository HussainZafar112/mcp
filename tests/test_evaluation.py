import json
import unittest
from pathlib import Path

from scripts.evaluate_host import answer_patterns, check_ai_answer, matches


ROOT = Path(__file__).resolve().parents[1]


class EvaluationTests(unittest.TestCase):
    def test_dataset_has_at_least_twenty_host_cases_and_qa_provenance(self):
        cases = json.loads((ROOT / "evaluations" / "cases.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(cases), 20)
        qa_cases = [case for case in cases if "qa_id" in case]
        self.assertGreaterEqual(len(qa_cases), 10)
        self.assertTrue(all("qa_gold" in case for case in qa_cases))

    def test_every_tool_is_covered_and_refusals_are_tested(self):
        cases = json.loads((ROOT / "evaluations" / "cases.json").read_text(encoding="utf-8"))
        read_tools = {"list_shifts", "get_shift_summary", "compare_shifts", "search_jobs", "search_operations",
                      "get_job_evidence", "search_dispatch_events", "search_robot_states", "search_kits",
                      "get_kit_job_references", "search_investigations"}
        covered = {case["tool_name"] for case in cases if not case.get("expect_refusal")}
        self.assertLessEqual(read_tools, covered)
        self.assertGreaterEqual(sum(bool(case.get("expect_refusal")) for case in cases), 5)

    def test_evaluation_comparisons(self):
        self.assertTrue(matches(7, 7))
        self.assertTrue(matches("FAILURE", "SUCCESS", "not_equals"))
        self.assertTrue(matches(3, 0, "gt"))
        self.assertTrue(matches("2026-07-30T05:05:20.290+05:00", "2026-07-30T00:05:20.29Z", "datetime"))
        self.assertTrue(matches([1, 2, 3, 4], 4, "length_equals"))
        self.assertFalse(matches([1, 2, 3], 4, "length_equals"))
        self.assertTrue(matches([{"job_count": 7}, {"job_count": 41}], 48, "sum:job_count"))
        self.assertFalse(matches([{"job_count": 7}], 48, "sum:job_count"))

    def test_every_case_has_answer_patterns_for_ai_mode(self):
        cases = json.loads((ROOT / "evaluations" / "cases.json").read_text(encoding="utf-8"))
        for case in cases:
            if case.get("expect_refusal"):
                continue  # refusal cases are tool-only; no question goes to the model
            with self.subTest(question=case["question"]):
                self.assertTrue(answer_patterns(case))
                self.assertNotIn("that shift", case["question"])

    def test_ai_answer_check_accepts_formatting_variants_and_rejects_wrong_values(self):
        count = {"question": "q", "tool_name": "get_shift_summary", "expected": 2145}
        self.assertEqual(check_ai_answer(count, "There were **2,145** events.", ["get_shift_summary"]), (True, True, []))
        self.assertFalse(check_ai_answer(count, "There were 12145 events.", ["get_shift_summary"])[1])
        self.assertFalse(check_ai_answer(count, "2145", ["search_jobs"])[0])
        with_alternative = {**count, "ai_tools_any": ["list_shifts"]}
        self.assertTrue(check_ai_answer(with_alternative, "2145", ["list_shifts"])[0])
        self.assertFalse(check_ai_answer(with_alternative, "2145", ["search_kits"])[0])
        moment = {"question": "q", "tool_name": "t", "expected": "2026-07-27T06:29:04.12Z", "comparison": "datetime"}
        self.assertTrue(check_ai_answer(moment, "First refusal at 6:29:04.12 UTC.", ["t"])[1])
        self.assertFalse(check_ai_answer(moment, "First refusal at 16:29:04 UTC.", ["t"])[1])
        zero = {"question": "q", "tool_name": "t", "expected": 0}
        self.assertTrue(check_ai_answer(zero, "There were no failed operations.", ["t"])[1])
        self.assertFalse(check_ai_answer(zero, "There were 3 failed operations.", ["t"])[1])
        label = {"question": "q", "tool_name": "t", "expected": "operation_started"}
        self.assertTrue(check_ai_answer(label, "It was an `operation_started` event.", ["t"])[1])


if __name__ == "__main__":
    unittest.main()
