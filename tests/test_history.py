import unittest
from contextlib import contextmanager
from datetime import datetime, timezone

from moroop_mcp import history


class FakeCursor:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params):
        self.db.statements.append((sql, params))

    def fetchone(self):
        now = datetime.now(timezone.utc)
        return {"id": 5, "created_at": now, "finished_at": now, "kind": "ask", "question": "q",
                "tool_name": None, "arguments": None, "status": "answered", "answer": "a",
                "tool_calls": [], "error": None, "duration_ms": 12, "provider": "p", "model": "m"}


class FakeDatabase:
    def __init__(self):
        self.statements = []

    @contextmanager
    def connection(self, *, readonly=True):
        assert readonly is False
        yield self

    def cursor(self, **_kwargs):
        return FakeCursor(self)

    def fetch_all(self, sql, params):
        self.statements.append((sql, params))
        return []


class HistoryTests(unittest.TestCase):
    def test_record_inserts_then_prunes_old_rows_in_one_transaction(self):
        db = FakeDatabase()
        row = history.record_call(db, kind="ask", status="answered", question="q", answer="a",
                                  tool_calls=[{"name": "list_shifts", "result": {"shifts": []}}])
        self.assertEqual(row["id"], 5)
        self.assertIsInstance(row["created_at"], str)
        self.assertEqual([sql for sql, _ in db.statements], [history.INSERT_SQL, history.PRUNE_SQL])
        self.assertEqual(db.statements[1][1], (history.HISTORY_MAX_ROWS,))

    def test_rejects_unknown_kind_and_status(self):
        with self.assertRaisesRegex(ValueError, "kind"):
            history.record_call(FakeDatabase(), kind="chat", status="answered", question="q")
        with self.assertRaisesRegex(ValueError, "status"):
            history.record_call(FakeDatabase(), kind="ask", status="success", question="q")

    def test_large_tool_results_are_capped(self):
        big = {"items": ["x" * 1000] * 200}
        capped = history.bounded_json(big, history.RESULT_MAX_BYTES)
        self.assertTrue(capped["truncated"])
        self.assertGreater(capped["bytes"], history.RESULT_MAX_BYTES)
        small = {"items": [1, 2]}
        self.assertEqual(history.bounded_json(small, history.RESULT_MAX_BYTES), small)

    def test_recent_filters_by_kind_and_status(self):
        db = FakeDatabase()
        history.recent_calls(db, 20, kind="tool_call", status="refused")
        sql, params = db.statements[0]
        self.assertIn("kind=%s AND status=%s", sql)
        self.assertEqual(params, ("tool_call", "refused", 20))


if __name__ == "__main__":
    unittest.main()
