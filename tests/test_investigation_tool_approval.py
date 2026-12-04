from __future__ import annotations

import asyncio
import json
import socket
import unittest
from unittest.mock import Mock, patch

import uvicorn
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from moroop_mcp.config import INVESTIGATION_ACTOR
from moroop_mcp.host.gateway import MCPGateway, create_mcp_client
from moroop_mcp.mcp_server import tools as investigation_tools


class InvestigationApprovalRoundTripTests(unittest.IsolatedAsyncioTestCase):
    async def _serve_probe(self, service: Mock, calls: list[tuple[str, dict]]):
        probe = MCPServer("investigation-approval-regression")
        probe.tool(name="open_investigation_probe")(investigation_tools.open_investigation)
        probe.tool(name="update_investigation_probe")(investigation_tools.update_investigation)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        web = uvicorn.Server(uvicorn.Config(
            probe.streamable_http_app(), host="127.0.0.1", port=port, log_level="critical",
        ))
        task = asyncio.create_task(web.serve(sockets=[sock]))
        while not web.started:
            await asyncio.sleep(0.02)

        async def call(tool_name: str, arguments: dict, details: dict) -> dict:
            approval_details = json.dumps(details, sort_keys=True, separators=(",", ":"))
            async with create_mcp_client(f"http://127.0.0.1:{port}/mcp") as client:
                result = await MCPGateway(client).call_tool(
                    tool_name, arguments, approval_grant={"details": approval_details},
                )
            calls.append((tool_name, result))
            return result

        return web, task, call

    async def test_open_and_update_complete_approval_round_trip_without_persisting(self):
        service = Mock()
        service.validate_investigation_evidence.return_value = None
        service.get_investigation.return_value = {"title": "Investigate failed job", "status": "open"}
        service.open_investigation.side_effect = ToolError("test stopped before persistence")
        service.update_investigation.side_effect = ToolError("test stopped before persistence")
        calls: list[tuple[str, dict]] = []
        evidence = [{
            "shift_id": "2026_07_27_evening",
            "entity_type": "job",
            "entity_id": "1f686cec-b37a-4ce0-b833-bfa9bf558291",
        }]
        open_args = {
            "title": "Investigate failed job",
            "summary": "Review the failed job and related operational records.",
            "priority": "normal",
            "evidence": evidence,
        }
        open_details = {**open_args, "actor": INVESTIGATION_ACTOR}
        update_args = {
            "investigation_id": 23,
            "expected_title": "Investigate failed job",
            "expected_status": "open",
            "status": "investigating",
            "note": "Started checking the linked source records.",
        }
        update_details = {
            "investigation_id": 23,
            "expected_title": "Investigate failed job",
            "current_status": "open",
            "requested_status": "investigating",
            "reason": update_args["note"],
            "actor": INVESTIGATION_ACTOR,
        }

        web, task, call = await self._serve_probe(service, calls)
        try:
            with patch.object(investigation_tools, "_service", return_value=service):
                open_result = await call("open_investigation_probe", open_args, open_details)
                update_result = await call("update_investigation_probe", update_args, update_details)
        finally:
            web.should_exit = True
            await task

        self.assertTrue(open_result["isError"])
        self.assertTrue(update_result["isError"])
        self.assertIn("test stopped before persistence", open_result["content"][0]["text"])
        self.assertIn("test stopped before persistence", update_result["content"][0]["text"])
        service.open_investigation.assert_called_once()
        service.update_investigation.assert_called_once()


if __name__ == "__main__":
    unittest.main()
