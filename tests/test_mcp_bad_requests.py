"""Bad requests sent through a real MCP client are refused cleanly.

Each refusal must come back as an MCP tool error (isError), must not reach the
data service, and must leave the server able to answer the next call.
"""
from __future__ import annotations

import asyncio
import socket
import unittest
from unittest.mock import Mock, patch

import uvicorn
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from moroop_mcp.host.gateway import MCPGateway, create_mcp_client
from moroop_mcp.mcp_server import tools


VALID_EVIDENCE = [{"shift_id": "2026_07_27_evening", "entity_type": "job", "entity_id": "job-1"}]
VALID_OPEN = {
    "title": "Investigate failed job",
    "summary": "Review the failed job and related operational records.",
    "priority": "normal",
    "evidence": VALID_EVIDENCE,
}


class MCPBadRequestTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        server = MCPServer("bad-request-probe")
        for name in ("search_jobs", "compare_shifts", "get_job_evidence", "open_investigation"):
            server.tool(name=name)(getattr(tools, name))
        tools.reject_unknown_arguments(server)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        self.url = f"http://127.0.0.1:{sock.getsockname()[1]}/mcp"
        self.web = uvicorn.Server(uvicorn.Config(server.streamable_http_app(), log_level="critical"))
        self.task = asyncio.create_task(self.web.serve(sockets=[sock]))
        while not self.web.started:
            await asyncio.sleep(0.02)
        self.service = Mock()
        self.service.search_jobs.return_value = {
            "items": [], "page": {"limit": 25, "offset": 0, "total": 0, "has_more": False},
        }
        patcher = patch.object(tools, "_service", return_value=self.service)
        patcher.start()
        self.addCleanup(patcher.stop)

    async def asyncTearDown(self):
        self.web.should_exit = True
        await self.task

    async def call(self, name: str, arguments: dict) -> dict:
        # No approval grant: the host's elicitation handler declines.
        async with create_mcp_client(self.url) as client:
            return await MCPGateway(client).call_tool(name, arguments)

    async def assert_refused(self, name: str, arguments: dict, message_part: str):
        result = await self.call(name, arguments)
        self.assertTrue(result.get("isError"), result)
        self.assertIn(message_part, result["content"][0]["text"])
        # The server is still healthy after the refusal.
        follow_up = await self.call("search_jobs", {"limit": 1})
        self.assertFalse(follow_up.get("isError"), follow_up)

    async def test_out_of_range_and_wrong_type_arguments_are_refused_before_any_query(self):
        cases = [
            ("search_jobs", {"limit": 500}, "limit"),
            ("search_jobs", {"offset": -1}, "offset"),
            ("search_jobs", {"outcome": "failed"}, "outcome"),
            ("search_jobs", {"late": "sometimes"}, "late"),
            ("search_jobs", {"released_from": "last tuesday"}, "released_from"),
            ("compare_shifts", {"shift_ids": ["2026_07_27_evening"]}, "shift_ids"),
            ("get_job_evidence", {"shift_id": "2026_07_27_evening"}, "job_id"),
            # A misspelled filter must be refused, not silently dropped (which
            # would search every shift and return a plausible wrong answer).
            ("search_jobs", {"shift": "2026_07_27_evening"}, "shift"),
            ("search_jobs", {"shift_id": "27 July evening"}, "shift_id"),
        ]
        for name, arguments, message_part in cases:
            with self.subTest(tool=name, arguments=arguments):
                await self.assert_refused(name, arguments, message_part)
        self.service.compare_shifts.assert_not_called()
        self.service.get_job_evidence.assert_not_called()
        # Only the healthy follow-up calls reached the service.
        for call in self.service.search_jobs.call_args_list:
            self.assertEqual(call.kwargs["limit"], 1)

    async def test_unknown_tool_is_refused(self):
        await self.assert_refused("drop_all_tables", {}, "drop_all_tables")

    async def test_write_without_approval_saves_nothing(self):
        self.service.validate_investigation_evidence.return_value = None
        await self.assert_refused("open_investigation", VALID_OPEN, "decline")
        self.service.open_investigation.assert_not_called()

    async def test_write_with_missing_evidence_record_is_refused_before_approval(self):
        self.service.validate_investigation_evidence.side_effect = ToolError(
            "Evidence job job-1 does not exist in shift 2026_07_27_evening"
        )
        await self.assert_refused("open_investigation", VALID_OPEN, "does not exist")
        self.service.open_investigation.assert_not_called()


if __name__ == "__main__":
    unittest.main()
