import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from moroop_mcp import protocol_log


class ProtocolLogTests(unittest.TestCase):
    def test_pairs_remote_tool_call_requests_with_results(self):
        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "protocol.jsonl"
            with patch.object(protocol_log, "PROTOCOL_LOG_PATH", log_path):
                started = datetime.now(timezone.utc).isoformat()
                protocol_log.append_protocol_message("host → MCP server", {
                    "jsonrpc": "2.0", "id": 7, "method": "tools/call",
                    "params": {"name": "search_jobs", "arguments": {"outcome": "FAILURE"}},
                })
                protocol_log.append_protocol_message("MCP server → host", {
                    "jsonrpc": "2.0", "id": 7,
                    "result": {"structuredContent": {"items": [{"id": "job-1"}]}},
                })
                calls = protocol_log.mcp_tool_calls_since(started)

        self.assertEqual(calls, [{
            "name": "search_jobs", "arguments": {"outcome": "FAILURE"},
            "result": {"structuredContent": {"items": [{"id": "job-1"}]}},
        }])


if __name__ == "__main__":
    unittest.main()
