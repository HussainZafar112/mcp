from __future__ import annotations

import unittest

from pydantic import ValidationError

from moroop_mcp.host.app import AskRequest


class HostRequestValidationTests(unittest.TestCase):
    def test_question_trims_whitespace_and_accepts_2000_characters(self):
        self.assertEqual(AskRequest(question="  jobs failed?  ").question, "jobs failed?")
        self.assertEqual(len(AskRequest(question="x" * 2000).question), 2000)

    def test_question_refuses_blank_and_more_than_2000_characters(self):
        for question in ("   ", "x" * 2001):
            with self.subTest(length=len(question)):
                with self.assertRaises(ValidationError):
                    AskRequest(question=question)


if __name__ == "__main__":
    unittest.main()
