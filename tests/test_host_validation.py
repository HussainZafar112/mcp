from __future__ import annotations

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from moroop_mcp.host import app as host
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


class FakeGateway:
    def __init__(self):
        self.calls = []

    async def list_tools(self):
        return [{"name": name} for name in ("open_investigation", "update_investigation", "list_shifts")]

    async def call_tool(self, name, arguments, *, approval_grant=None):
        self.calls.append((name, approval_grant))
        return {"isError": False, "structuredContent": {}}


class ReadOnlyDeploymentTests(unittest.TestCase):
    def setUp(self):
        self.gateway = FakeGateway()
        host.app.state.mcp_gateway = self.gateway
        # Without a `with` block TestClient skips the lifespan, so no MCP server starts.
        self.client = TestClient(host.app)

    def call(self, tool_name):
        return self.client.post("/api/call", json={"tool_name": tool_name, "arguments": {}, "user_approved": True})

    def test_writes_disabled_refuses_both_write_tools_even_with_approval_flag(self):
        with patch.object(host, "ALLOW_WRITES", False):
            for tool_name in ("open_investigation", "update_investigation"):
                with self.subTest(tool=tool_name):
                    response = self.call(tool_name)
                    self.assertEqual(response.status_code, 403)
                    self.assertIn("disabled", response.json()["detail"])
            policy = self.client.get("/api/investigation-policy").json()
        self.assertEqual(self.gateway.calls, [])
        self.assertFalse(policy["writes_enabled"])
        self.assertIn("Run the project locally", policy["writes_disabled_message"])

    def test_writes_disabled_still_allows_read_tools(self):
        with patch.object(host, "ALLOW_WRITES", False):
            response = self.call("list_shifts")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.gateway.calls, [("list_shifts", None)])

    def test_writes_enabled_passes_approved_write_to_mcp(self):
        with patch.object(host, "ALLOW_WRITES", True):
            response = self.call("open_investigation")
            policy = self.client.get("/api/investigation-policy").json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.gateway.calls[0][0], "open_investigation")
        self.assertTrue(policy["writes_enabled"])


if __name__ == "__main__":
    unittest.main()
