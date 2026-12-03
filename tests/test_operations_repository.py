from datetime import datetime, timezone
import unittest

from moroop_mcp.repositories import operations
from moroop_mcp.services.operations import OperationsService


_DEFAULT = object()


class FakeDatabase:
    def __init__(self, one=_DEFAULT, many=None):
        self.one = {"total": 0} if one is _DEFAULT else one
        self.many = many or []
        self.calls = []

    def fetch_one(self, statement, params=()):
        self.calls.append(("one", statement, params))
        if "min(created_at)" in statement:
            return {"first_record": None, "last_record": None}
        return self.one

    def fetch_all(self, statement, params=()):
        self.calls.append(("many", statement, params))
        if "FROM moroop.operations" in statement and "ORDER BY id" in statement:
            return [{"id": "op-1"}]
        return self.many


class RepositoryTests(unittest.TestCase):
    def test_job_filters_are_bound_and_paged(self):
        db = FakeDatabase(one={"total": 3}, many=[{"id": "job-1"}])
        lower = datetime(2026, 7, 27, tzinfo=timezone.utc)
        result = operations.search_jobs(
            db, shift_id="2026_07_27_evening", state=None, outcome="FAILURE",
            job_type="kit supply", kit_id="K025", released_from=lower, released_to=None,
            limit=10, offset=20,
        )
        self.assertEqual(result["page"], {"limit": 10, "offset": 20, "total": 3, "has_more": False})
        page_call = db.calls[1]
        self.assertIn("payload->>'kit_id' = %s", page_call[1])
        self.assertIn("release_date >= %s", page_call[1])
        self.assertEqual(page_call[2], ("2026_07_27_evening", "FAILURE", "kit supply", "K025", lower, 10, 20))
        self.assertNotIn("%", " ".join(str(value) for value in page_call[2]))

    def test_job_evidence_follows_composite_shift_keys(self):
        db = FakeDatabase(one={"id": "job-1"})
        result = operations.get_job_evidence(db, "2026_07_27_morning", "job-1", 50)
        self.assertTrue(result["found"])
        event_call = db.calls[-1]
        self.assertIn("operation_id = ANY(%s::text[])", event_call[1])
        self.assertEqual(event_call[2], ("2026_07_27_morning", ["op-1"], 51))

    def test_unknown_job_does_not_issue_link_queries(self):
        db = FakeDatabase(one=None)
        result = operations.get_job_evidence(db, "shift", "missing", 20)
        self.assertFalse(result["found"])
        self.assertEqual(len(db.calls), 1)

    def test_robot_table_and_sensor_column_are_allowlisted(self):
        db = FakeDatabase()
        result = operations.search_robot_states(
            db, source="cleaned", shift_id="2026_07_27_evening", state=None,
            stuck_reason=None, position_id=None, navigating_to_position_id=None,
            is_robot_charging=None, battery_sensor="tl", charge_below=42,
            from_time=None, to_time=None, include_diagnostics=False, limit=10, offset=0,
        )
        self.assertEqual(result["page"]["total"], 0)
        statement = db.calls[1][1]
        self.assertIn("FROM moroop.robot_state_cleaned", statement)
        self.assertIn("tl_charge_state < %s", statement)
        self.assertNotIn("diagnostics", statement)

    def test_raw_source_uses_fixed_raw_table(self):
        db = FakeDatabase()
        operations.search_robot_states(
            db, source="raw", shift_id=None, state=None, stuck_reason=None,
            position_id=None, navigating_to_position_id=None, is_robot_charging=None,
            battery_sensor=None, charge_below=None, from_time=None, to_time=None,
            include_diagnostics=True, limit=10, offset=0,
        )
        self.assertIn("FROM moroop.robot_state_raw", db.calls[1][1])
        self.assertIn("diagnostics", db.calls[1][1])

    def test_reversed_time_range_is_refused_before_query(self):
        db = FakeDatabase()
        service = OperationsService(db)
        with self.assertRaisesRegex(ValueError, "from_time"):
            service.search_dispatch_events(
                shift_id=None, operation_id=None, event_type=None,
                from_time=datetime(2026, 7, 29, tzinfo=timezone.utc),
                to_time=datetime(2026, 7, 28, tzinfo=timezone.utc), limit=10, offset=0,
            )
        self.assertEqual(db.calls, [])


if __name__ == "__main__":
    unittest.main()
