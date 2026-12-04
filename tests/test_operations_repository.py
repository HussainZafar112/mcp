from datetime import datetime, timezone
import unittest
from unittest.mock import patch
from mcp.server.mcpserver.exceptions import ToolError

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
        if "FROM moroop.operations" in statement and "ORDER BY COALESCE" in statement:
            return [{"id": "op-1"}]
        return self.many

    def execute_write(self, statement, params=()):
        self.calls.append(("write", statement, params))
        return {"id": 17, "note": params[3]}


class RepositoryTests(unittest.TestCase):
    def test_job_filters_are_bound_and_paged(self):
        db = FakeDatabase(one={"total": 3}, many=[{"id": "job-1"}])
        lower = datetime(2026, 7, 27, tzinfo=timezone.utc)
        result = operations.search_jobs(
            db, shift_id="2026_07_27_evening", job_id="job-1", state=None, outcome="FAILURE",
            job_type="kit supply", kit_id="K025", released_from=lower, released_to=None,
            due_from=None, due_to=None, termination_reason=None, late=None,
            sort_by="created_at", sort_order="asc",
            limit=10, offset=20,
        )
        self.assertEqual(result["page"], {"limit": 10, "offset": 20, "total": 3, "has_more": False})
        page_call = db.calls[1]
        self.assertIn("ORDER BY created_at ASC NULLS LAST, shift_id, id", page_call[1])
        self.assertIn("payload->>'kit_id' = %s", page_call[1])
        self.assertIn("release_date >= %s", page_call[1])
        self.assertIn("id = %s", page_call[1])
        self.assertEqual(page_call[2], ("2026_07_27_evening", "job-1", "FAILURE", "kit supply", "K025", lower, 10, 20))
        self.assertNotIn("%", " ".join(str(value) for value in page_call[2]))

    def test_job_due_termination_lateness_and_sort_filters(self):
        db = FakeDatabase(one={"total": 1}, many=[{"id": "job-1"}])
        operations.search_jobs(
            db, shift_id=None, job_id=None, state=None, outcome=None, job_type=None, kit_id=None,
            released_from=None, released_to=None, due_from=None, due_to=None,
            termination_reason="TIMEOUT", late=True, sort_by="finish_time", sort_order="desc",
            limit=1, offset=0,
        )
        query = db.calls[1][1]
        self.assertIn("termination_reason = %s", query)
        self.assertIn("finish_time > due_date", query)
        self.assertIn("ORDER BY finish_time DESC NULLS LAST", query)
        self.assertEqual(db.calls[1][2], ("TIMEOUT", 1, 0))

    def test_operation_goal_and_time_filters_are_bound(self):
        db = FakeDatabase(one={"total": 1}, many=[])
        when = datetime(2026, 7, 27, tzinfo=timezone.utc)
        operations.search_operations(
            db, shift_id="s1", job_id=None, state=None, outcome=None, min_priority=None, min_retry_count=None,
            goal="kitting", created_from=None, created_to=None, started_from=when, started_to=None,
            finished_from=None, finished_to=None, termination_reason=None,
            sort_by="start_time", sort_order="asc", limit=10, offset=0,
        )
        query = db.calls[1]
        self.assertIn("payload->>'goal' = %s", query[1])
        self.assertIn("start_time >= %s", query[1])
        self.assertEqual(query[2], ("s1", when, "kitting", 10, 0))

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
            sort_by="created_at", sort_order="asc",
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
            sort_by="created_at", sort_order="asc",
        )
        self.assertIn("FROM moroop.robot_state_raw", db.calls[1][1])
        self.assertIn("diagnostics", db.calls[1][1])

    def test_reversed_time_range_is_refused_before_query(self):
        db = FakeDatabase()
        service = OperationsService(db)
        from mcp.server.mcpserver.exceptions import ToolError
        with self.assertRaisesRegex(ToolError, "from_time"):
            service.search_dispatch_events(
                shift_id=None, operation_id=None, event_type=None,
                from_time=datetime(2026, 7, 29, tzinfo=timezone.utc),
                to_time=datetime(2026, 7, 28, tzinfo=timezone.utc), limit=10, offset=0,
            )
        self.assertEqual(db.calls, [])

    def test_dispatch_event_search_filters_pages_and_binds_values(self):
        db = FakeDatabase(one={"total": 2}, many=[{"id": "event-1"}])
        lower = datetime(2026, 7, 27, tzinfo=timezone.utc)
        upper = datetime(2026, 7, 28, tzinfo=timezone.utc)
        result = operations.search_dispatch_events(
            db, shift_id="2026_07_27_evening", operation_id="op-1",
            event_type="operation_start_denied", from_time=lower, to_time=upper,
            limit=1, offset=0,
        )
        self.assertEqual(result["page"], {"limit": 1, "offset": 0, "total": 2, "has_more": True})
        count_sql, count_args = db.calls[0][1:]
        page_sql, page_args = db.calls[1][1:]
        self.assertIn("event_type = %s", count_sql)
        self.assertIn("created_at >= %s", count_sql)
        self.assertIn("created_at <= %s", count_sql)
        self.assertIn("ORDER BY created_at ASC NULLS LAST, shift_id, id", page_sql)
        self.assertEqual(count_args, ("2026_07_27_evening", "op-1", "operation_start_denied", lower, upper))
        self.assertEqual(page_args, (*count_args, 1, 0))

    def test_kit_search_binds_filters_and_pages(self):
        db = FakeDatabase(one={"total": 2}, many=[{"kit_id": "K025"}])
        result = operations.search_kits(
            db, kit_id="K025", color=None, size="M", min_quantity=1, limit=1, offset=0,
        )
        self.assertEqual(result["page"]["total"], 2)
        self.assertEqual(db.calls[1][2], ("K025", "M", 1, 1, 0))
        self.assertIn("quantity >= %s", db.calls[1][1])

    def test_list_shifts_explains_observed_windows_not_schedule(self):
        db = FakeDatabase(many=[{
            "shift_id": "2026_07_27_evening", "jobs": 154, "operations": 535,
            "dispatch_events": 2145, "robot_state_raw": 15201, "robot_state_cleaned": 15038,
            "observed_start_utc": None, "observed_end_utc": None,
        }])
        result = operations.list_shifts(db)
        self.assertIn("not scheduled shift boundaries", result["window_note"])
        self.assertEqual(result["shifts"][0]["shift_id"], "2026_07_27_evening")
        self.assertEqual(result["time_basis"], "UTC")

    def test_shift_summary_returns_not_found_without_fabricating_counts(self):
        db = FakeDatabase(one={"total": 0})
        self.assertEqual(operations.get_shift_summary(db, "missing-shift"), {"found": False, "shift_id": "missing-shift"})
        self.assertEqual(len(db.calls), 1)

    def test_shift_summary_returns_record_counts_and_outcome_groups(self):
        class SummaryDatabase(FakeDatabase):
            def fetch_one(self, statement, params=()):
                self.calls.append(("one", statement, params))
                if "min(created_at)" in statement:
                    return {"observed_start_utc": "start", "observed_end_utc": "end"}
                return {"total": 3}

            def fetch_all(self, statement, params=()):
                self.calls.append(("many", statement, params))
                if "outcome AS value" in statement:
                    return [{"value": "FAILURE", "count": 1}, {"value": "SUCCESS", "count": 2}]
                return []

        result = operations.get_shift_summary(SummaryDatabase(), "s1")
        self.assertTrue(result["found"])
        self.assertEqual(result["record_counts"], {
            "jobs": 3, "operations": 3, "dispatch_events": 3, "robot_state_cleaned": 3,
        })
        self.assertEqual(result["job_outcomes"][0], {"value": "FAILURE", "count": 1})
        self.assertEqual(result["telemetry_window_utc"], {"observed_start_utc": "start", "observed_end_utc": "end"})

    def test_compare_shifts_preserves_requested_order_and_rejects_duplicates(self):
        service = OperationsService(FakeDatabase())
        with patch.object(operations, "get_shift_summary", side_effect=[{"shift_id": "s2"}, {"shift_id": "s1"}]) as get_summary:
            result = service.compare_shifts(["s2", "s1"])
        self.assertEqual(result, {"shifts": [{"shift_id": "s2"}, {"shift_id": "s1"}]})
        self.assertEqual([call.args[1] for call in get_summary.call_args_list], ["s2", "s1"])
        with self.assertRaisesRegex(ToolError, "unique"):
            service.compare_shifts(["s1", "s1"])

    def test_kit_usage_joins_on_payload_kit_id(self):
        db = FakeDatabase(one={"total": 1}, many=[{"kit_id": "K025", "quantity": 8}])
        result = operations.get_kit_references(db, "K025")
        self.assertTrue(result["found"])
        self.assertEqual(db.calls[1][2], ("K025",))
        self.assertIn("payload->>'kit_id'=%s", db.calls[1][1])


if __name__ == "__main__":
    unittest.main()
