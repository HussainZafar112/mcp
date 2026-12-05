import unittest
from types import SimpleNamespace
from contextlib import contextmanager
from datetime import datetime, timezone
from unittest.mock import Mock

from mcp.server.mcpserver.exceptions import ToolError
from moroop_mcp.repositories import investigations
from moroop_mcp.services.operations import OperationsService


class InvestigationServiceTests(unittest.TestCase):
    def test_rejects_blank_title_and_summary_before_repository_call(self):
        service = OperationsService(object())
        with self.assertRaisesRegex(ToolError, "title"):
            service.open_investigation(
                title="   ", summary="A meaningful summary", priority="normal",
                evidence=[{"shift_id": "s", "entity_type": "job", "entity_id": "j"}],
                created_by="actor",
            )
        with self.assertRaisesRegex(ToolError, "summary"):
            service.open_investigation(
                title="Valid title", summary="  ", priority="normal",
                evidence=[{"shift_id": "s", "entity_type": "job", "entity_id": "j"}],
                created_by="actor",
            )

    def test_rejects_missing_duplicate_and_excess_evidence(self):
        service = OperationsService(object())
        base = {"title": "Investigate slowdown", "summary": "Observed slowdown near aisle 3.",
                "priority": "normal", "created_by": "actor"}
        with self.assertRaisesRegex(ToolError, "between 1 and 20"):
            service.open_investigation(**base, evidence=[])
        duplicate = {"shift_id": "s", "entity_type": "job", "entity_id": "j"}
        with self.assertRaisesRegex(ToolError, "unique"):
            service.open_investigation(**base, evidence=[duplicate, duplicate])
        with self.assertRaisesRegex(ToolError, "between 1 and 20"):
            service.open_investigation(**base, evidence=[duplicate] * 21)


class EvidenceReferenceTests(unittest.TestCase):
    def test_unknown_evidence_types_are_rejected_without_dynamic_sql(self):
        cursor = Mock()
        with self.assertRaisesRegex(ValueError, "Unsupported evidence"):
            investigations._exists(cursor, "s", "jobs; DROP TABLE jobs", "1")
        cursor.execute.assert_not_called()


class InvestigationRepositoryTests(unittest.TestCase):
    def test_search_filters_pages_and_returns_each_investigations_evidence_and_events(self):
        from unittest.mock import Mock

        db = Mock()
        db.fetch_one.return_value = {"total": 2}
        investigation = {"id": 12, "title": "Robot blocked", "status": "open"}
        evidence = [{"shift_id": "2026_07_27_evening", "entity_type": "job", "entity_id": "job-1"}]
        events = [{"event_type": "opened", "new_status": "open"}]
        db.fetch_all.side_effect = [[investigation], evidence, events]

        result = investigations.search_investigations(
            db, priority="normal", shift_id="2026_07_27_evening", limit=1, offset=0,
        )

        self.assertEqual(result["page"], {"limit": 1, "offset": 0, "total": 2, "has_more": True})
        self.assertEqual(result["items"][0]["evidence"], evidence)
        self.assertEqual(result["items"][0]["events"], events)
        count_sql, count_args = db.fetch_one.call_args.args
        self.assertIn("i.priority=%s", count_sql)
        self.assertIn("EXISTS (SELECT 1 FROM moroop.investigation_evidence", count_sql)
        self.assertEqual(count_args, ("normal", "2026_07_27_evening"))
        listing_sql, listing_args = db.fetch_all.call_args_list[0].args
        self.assertIn("ORDER BY i.updated_at DESC,i.id DESC", listing_sql)
        self.assertEqual(listing_args, ("normal", "2026_07_27_evening", 1, 0))

    def test_open_writes_parent_evidence_and_initial_audit_event_in_one_transaction(self):
        now = datetime.now(timezone.utc)

        class Cursor:
            def __init__(self):
                self.calls = []
                self.current_row = None

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def execute(self, statement, params):
                self.calls.append((statement, params))
                if statement.startswith("SELECT 1"):
                    self.current_row = {"found": 1}
                elif "INSERT INTO moroop.investigations" in statement:
                    self.current_row = {
                        "id": 12, "title": "Investigate slowdown",
                        "summary": "Observed slowdown near aisle 3.", "priority": "normal",
                        "status": "open", "created_by": "northgate-mcp",
                        "created_at": now, "updated_at": now,
                    }
                else:
                    self.current_row = None

            def fetchone(self):
                return self.current_row

        class Connection:
            def __init__(self):
                self.query_cursor = Cursor()

            def cursor(self, **_kwargs):
                return self.query_cursor

        connection = Connection()

        class Database:
            @contextmanager
            def connection(self, *, readonly=True):
                assert readonly is False
                yield connection

        result = investigations.open_investigation(
            Database(), title="Investigate slowdown",
            summary="Observed slowdown near aisle 3.", priority="normal",
            evidence=[{"shift_id": "shift-1", "entity_type": "job", "entity_id": "job-1"}],
            created_by="northgate-mcp",
        )
        statements = [call[0] for call in connection.query_cursor.calls]
        self.assertEqual(result["investigation"]["id"], 12)
        self.assertEqual(statements.count("SELECT 1 FROM moroop.jobs WHERE shift_id=%s AND id=%s"), 1)
        self.assertEqual(sum("INSERT INTO moroop.investigations " in sql for sql in statements), 1)
        self.assertEqual(sum("INSERT INTO moroop.investigation_evidence " in sql for sql in statements), 1)
        self.assertEqual(sum("INSERT INTO moroop.investigation_events " in sql for sql in statements), 1)
        # The duplicate check runs inside the same transaction, after the lock and before any insert.
        lock = next(i for i, sql in enumerate(statements) if "pg_advisory_xact_lock" in sql)
        duplicate = next(i for i, sql in enumerate(statements) if sql == investigations.DUPLICATE_SQL)
        first_insert = next(i for i, sql in enumerate(statements) if sql.startswith("INSERT"))
        self.assertLess(lock, duplicate)
        self.assertLess(duplicate, first_insert)

    def test_open_refuses_duplicate_of_active_investigation_before_writing(self):
        class Cursor:
            def __init__(self):
                self.calls = []
                self.current_row = None

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def execute(self, statement, params):
                self.calls.append(statement)
                self.current_row = {"id": 7, "status": "investigating"} if statement == investigations.DUPLICATE_SQL else None

            def fetchone(self):
                return self.current_row

        cursor = Cursor()

        class Database:
            @contextmanager
            def connection(self, *, readonly=True):
                yield SimpleNamespace(cursor=lambda **_kwargs: cursor)

        with self.assertRaisesRegex(ValueError, "Investigation 7 is already investigating"):
            investigations.open_investigation(
                Database(), title="Investigate slowdown", summary="Observed slowdown near aisle 3.",
                priority="normal", evidence=[{"shift_id": "s", "entity_type": "job", "entity_id": "j"}],
                created_by="northgate-mcp",
            )
        self.assertFalse(any(sql.startswith("INSERT") for sql in cursor.calls))

    def test_search_filters_by_id_and_status(self):
        class Database:
            def __init__(self):
                self.queries = []

            def fetch_one(self, sql, params):
                self.queries.append((sql, params))
                return {"total": 0}

            def fetch_all(self, sql, params):
                self.queries.append((sql, params))
                return []

        db = Database()
        investigations.search_investigations(db, investigation_id=4, status="open", priority=None,
                                             shift_id=None, limit=10, offset=0)
        count_sql, count_params = db.queries[0]
        self.assertIn("i.id=%s", count_sql)
        self.assertIn("i.status=%s", count_sql)
        self.assertEqual(count_params, (4, "open"))

    def test_update_locks_checks_status_and_appends_audit_event(self):
        now = datetime.now(timezone.utc)

        class Cursor:
            def __init__(self):
                self.calls = []
                self.current_row = None

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def execute(self, statement, params):
                self.calls.append((statement, params))
                if "FOR UPDATE" in statement:
                    self.current_row = {"title": "Robot blocked", "status": "open"}
                elif statement.startswith("UPDATE moroop.investigations"):
                    self.current_row = {
                        "id": 12, "title": "Robot blocked", "summary": "Obstacle seen in aisle 3.",
                        "priority": "high", "status": "resolved", "created_by": "northgate-mcp",
                        "created_at": now, "updated_at": now,
                    }
                elif statement.startswith("INSERT INTO moroop.investigation_events"):
                    self.current_row = {
                        "event_type": "status_changed", "previous_status": "open",
                        "new_status": "resolved", "note": "Obstacle cleared.",
                        "actor": "northgate-mcp", "created_at": now,
                    }

            def fetchone(self):
                return self.current_row

        class Connection:
            def __init__(self):
                self.query_cursor = Cursor()

            def cursor(self, **_kwargs):
                return self.query_cursor

        connection = Connection()

        class Database:
            @contextmanager
            def connection(self, *, readonly=True):
                assert readonly is False
                yield connection

        result = investigations.update_investigation(
            Database(), investigation_id=12, expected_title="Robot blocked",
            expected_status="open", status="resolved", note="Obstacle cleared.",
            actor="northgate-mcp",
        )
        statements = [call[0] for call in connection.query_cursor.calls]
        self.assertEqual(result["investigation"]["status"], "resolved")
        self.assertEqual(result["event"]["previous_status"], "open")
        self.assertIn("FOR UPDATE", statements[0])
        self.assertEqual(sum(statement.startswith("UPDATE moroop.investigations") for statement in statements), 1)
        self.assertEqual(sum("INSERT INTO moroop.investigation_events " in statement for statement in statements), 1)

    def test_update_refuses_if_status_changed_since_confirmation(self):
        class Cursor:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def execute(self, *_args):
                pass

            def fetchone(self):
                return {"title": "Robot blocked", "status": "investigating"}

        class Connection:
            def cursor(self, **_kwargs):
                return Cursor()

        class Database:
            @contextmanager
            def connection(self, *, readonly=True):
                assert readonly is False
                yield Connection()

        with self.assertRaisesRegex(ValueError, "changed after approval"):
            investigations.update_investigation(
                Database(), investigation_id=12, expected_title="Robot blocked",
                expected_status="open", status="resolved", note="Obstacle cleared.",
                actor="northgate-mcp",
            )

    def test_telemetry_evidence_ids_must_be_integers(self):
        cursor = Mock()
        with self.assertRaisesRegex(ValueError, "must be an integer"):
            investigations._exists(cursor, "s", "robot_state_cleaned", "not-an-id")
        cursor.execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
