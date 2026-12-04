import tempfile
import unittest
from pathlib import Path

from moroop_mcp.assistant_history import recent_assistant_calls, record_assistant_call


class AssistantHistoryTests(unittest.TestCase):
    def test_persists_success_and_error_without_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.sqlite3"
            success = record_assistant_call(
                question="Summarize shift s1", provider="openrouter", model="model-id",
                status="success", answer="Two jobs.", tool_calls=[{"name": "get_shift_summary"}],
                duration_ms=120, path=path,
            )
            failure = record_assistant_call(
                question="Retry shift s1", provider="openrouter", model="model-id",
                status="error", error="Temporary provider error", path=path,
            )
            history = recent_assistant_calls(path=path)
            self.assertEqual([item["id"] for item in history], [failure["id"], success["id"]])
            self.assertEqual(history[1]["answer"], "Two jobs.")
            self.assertEqual(history[1]["tool_calls"], [{"name": "get_shift_summary"}])
            self.assertEqual(history[0]["error"], "Temporary provider error")
            self.assertNotIn("api_key", " ".join(history[0].keys()).lower())


if __name__ == "__main__":
    unittest.main()
