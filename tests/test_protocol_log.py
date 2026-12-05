import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from moroop_mcp import protocol_log


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=None):
        self.connection.statements.append((sql, params))

    def mogrify(self, sql, params):  # used by execute_values
        return repr(params).encode()


class FakeConnection:
    def __init__(self, fail=False):
        self.fail = fail
        self.closed = False
        self.autocommit = False
        self.statements = []
        self.rows = []

    def cursor(self):
        if self.fail:
            raise RuntimeError("database unavailable")
        return FakeCursor(self)

    def close(self):
        self.closed = True


class DescribeMessageTests(unittest.TestCase):
    def test_extracts_method_and_id(self):
        row = protocol_log.describe_message("host → MCP server", {
            "jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "search_jobs"},
        })
        self.assertEqual(row["method"], "tools/call")
        self.assertEqual(row["rpc_id"], "7")
        self.assertFalse(row["truncated"])
        self.assertEqual(row["message"]["params"]["name"], "search_jobs")

    def test_oversized_message_is_stored_as_a_marked_preview(self):
        big = {"jsonrpc": "2.0", "id": 3, "result": {"text": "x" * (protocol_log.MESSAGE_MAX_BYTES + 10)}}
        row = protocol_log.describe_message("MCP server → host", big)
        self.assertTrue(row["truncated"])
        self.assertGreater(row["size_bytes"], protocol_log.MESSAGE_MAX_BYTES)
        self.assertEqual(row["message"]["id"], 3)
        self.assertLessEqual(len(row["message"]["preview"].encode()), protocol_log.MESSAGE_MAX_BYTES)


class WriterTests(unittest.TestCase):
    def test_writes_messages_in_order_and_prunes(self):
        connection = FakeConnection()
        inserted = []
        writer = protocol_log.ProtocolLogWriter(connect=lambda: connection)
        with patch.object(protocol_log, "execute_values",
                          lambda cursor, sql, rows: inserted.extend(rows)):
            writer.append("host → MCP server", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
            writer.append("MCP server → host", {"jsonrpc": "2.0", "id": 1, "result": {"tools": []}})
            self.assertTrue(writer.flush())
        self.assertEqual([row[1] for row in inserted], ["host → MCP server", "MCP server → host"])
        self.assertEqual(inserted[0][2], "tools/list")
        self.assertTrue(connection.autocommit)
        pruning = [sql for sql, _ in connection.statements]
        self.assertIn(protocol_log.PRUNE_BY_ROWS_SQL, pruning)
        self.assertIn(protocol_log.PRUNE_BY_BYTES_SQL, pruning)

    def test_database_failure_drops_messages_without_raising(self):
        writer = protocol_log.ProtocolLogWriter(connect=lambda: FakeConnection(fail=True))
        with patch.object(protocol_log.time, "sleep"):
            writer.append("host → MCP server", {"jsonrpc": "2.0", "id": 1, "method": "ping"})
            self.assertTrue(writer.flush())
        self.assertEqual(writer.dropped, 1)


class RecentMessagesTests(unittest.TestCase):
    def test_returns_oldest_first_with_after_id_filter(self):
        now = datetime.now(timezone.utc)

        class Database:
            def fetch_all(self, sql, params):
                self.sql, self.params = sql, params
                return [
                    {"id": 9, "logged_at": now, "direction": "MCP server → host", "method": None, "rpc_id": "2",
                     "size_bytes": 10, "truncated": False, "message": {"id": 2}},
                    {"id": 8, "logged_at": now, "direction": "host → MCP server", "method": "tools/call", "rpc_id": "2",
                     "size_bytes": 10, "truncated": False, "message": {"id": 2}},
                ]

        db = Database()
        messages = protocol_log.recent_protocol_messages(db, 50, after_id=7)
        self.assertEqual([m["id"] for m in messages], [8, 9])
        self.assertIn("id > %s", db.sql)
        self.assertEqual(db.params, (7, 50))
        self.assertEqual(messages[0]["transport"], "streamable-http")


class WireLogTests(unittest.IsolatedAsyncioTestCase):
    async def test_records_request_and_json_response(self):
        logged = []

        async def app(scope, receive, send):
            await receive()
            await send({"type": "http.response.start", "status": 200,
                        "headers": [(b"content-type", b"application/json")]})
            await send({"type": "http.response.body", "body": json.dumps({"jsonrpc": "2.0", "id": 1, "result": {}}).encode()})

        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode()

        async def receive():
            return {"type": "http.request", "body": request, "more_body": False}

        async def send(_message):
            return None

        with patch.object(protocol_log, "append_protocol_message", lambda d, m: logged.append((d, m))):
            await protocol_log.ProtocolWireLog(app)({"type": "http"}, receive, send)
        self.assertEqual([d for d, _ in logged], ["host → MCP server", "MCP server → host"])
        self.assertEqual(logged[0][1]["method"], "tools/list")


if __name__ == "__main__":
    unittest.main()
