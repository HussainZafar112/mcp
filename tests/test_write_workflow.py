"""End-to-end check of the two write tools through a real MCP client over stdio.

The client starts the server the way Claude Code or Claude Desktop does
(python -m moroop_mcp.mcp_server) and talks to the real PostgreSQL database.
The elicitation callback stands in for the person who clicks Approve or
Decline in the client's approval prompt.

It writes to the database, so it only runs when asked:

    MOROOP_DB_TESTS=1 python -m pytest tests/test_write_workflow.py -v

Every investigation it opens has a "[write test]" title and is deleted at the
end, pass or fail, together with its evidence links and audit events.
"""
from __future__ import annotations

import asyncio
import os
import sys
import unittest
import uuid

import psycopg2
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from mcp.types import ElicitResult

from moroop_mcp.config import INVESTIGATION_ACTOR, database_dsn

PREFIX = "[write test]"
SHIFT = "2026_07_29_evening"


def server() -> StdioServerParameters:
    return StdioServerParameters(command=sys.executable, args=["-m", "moroop_mcp.mcp_server"])


def text(result) -> str:
    return " ".join(part.text for part in result.content if getattr(part, "type", "") == "text")


def count_rows(sql: str, params: tuple) -> int:
    with psycopg2.connect(database_dsn()) as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()[0]


@unittest.skipUnless(os.environ.get("MOROOP_DB_TESTS") == "1", "writes to PostgreSQL; set MOROOP_DB_TESTS=1 to run")
class WriteWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.decisions: list[str] = []
        self.prompts: list[str] = []
        self.title = f"{PREFIX} obstacle stops {uuid.uuid4().hex[:8]}"

    def tearDown(self) -> None:
        with psycopg2.connect(database_dsn()) as conn, conn.cursor() as cur:
            cur.execute("SELECT id FROM moroop.investigations WHERE title LIKE %s", (PREFIX + "%",))
            ids = [row[0] for row in cur.fetchall()]
            if ids:
                cur.execute("DELETE FROM moroop.investigation_events WHERE investigation_id = ANY(%s)", (ids,))
                cur.execute("DELETE FROM moroop.investigation_evidence WHERE investigation_id = ANY(%s)", (ids,))
                cur.execute("DELETE FROM moroop.investigations WHERE id = ANY(%s)", (ids,))

    async def person(self, context, params):
        """The person at the client: answers each approval prompt in turn."""
        self.prompts.append(params.message)
        choice = self.decisions.pop(0) if self.decisions else "decline"
        if choice == "accept":
            return ElicitResult(action="accept", content={"approved": True})
        return ElicitResult(action=choice)

    def saved(self, title: str | None = None) -> int:
        return count_rows("SELECT count(*) FROM moroop.investigations WHERE title = %s", (title or self.title,))

    def test_open_update_and_refusals(self) -> None:
        asyncio.run(self._workflow())

    async def _workflow(self) -> None:
        async with Client(server(), elicitation_callback=self.person) as client:
            tools = {tool.name: tool for tool in (await client.list_tools()).tools}
            # 1. Both write tools are listed and marked as not read-only.
            for name in ("open_investigation", "update_investigation"):
                self.assertIn(name, tools)
                self.assertFalse(tools[name].annotations.read_only_hint)

            found = (await client.call_tool("search_robot_states", {
                "shift_id": SHIFT, "stuck_reason": "ObstacleInTheWay", "limit": 1})).structured_content
            record_id = str(found["items"][0]["id"])
            evidence = [{"shift_id": SHIFT, "entity_type": "robot_state_cleaned", "entity_id": record_id}]
            open_args = {"title": self.title, "priority": "normal", "evidence": evidence,
                         "summary": "Obstacle stops in one shift; check whether one aisle is blocked."}

            # 2. The person declines: refused, nothing saved.
            self.decisions.append("decline")
            result = await client.call_tool("open_investigation", open_args)
            self.assertTrue(result.is_error)
            self.assertIn("decline", text(result))
            self.assertEqual(self.saved(), 0)

            # 3. The prompt the person saw named the title, evidence and actor.
            self.assertIn(self.title, self.prompts[-1])
            self.assertIn(f"robot_state_cleaned {record_id} in {SHIFT}", self.prompts[-1])
            self.assertIn(INVESTIGATION_ACTOR, self.prompts[-1])

            # 4. The person cancels (closes the prompt): also nothing saved.
            self.decisions.append("cancel")
            result = await client.call_tool("open_investigation", open_args)
            self.assertTrue(result.is_error)
            self.assertEqual(self.saved(), 0)

            # 5. The person approves: saved once, status open, by the configured actor.
            self.decisions.append("accept")
            result = await client.call_tool("open_investigation", open_args)
            self.assertFalse(result.is_error, text(result))
            investigation = result.structured_content["investigation"]
            self.assertEqual((investigation["status"], investigation["created_by"]), ("open", INVESTIGATION_ACTOR))
            self.assertEqual(self.saved(), 1)

            # 6. The same investigation again is refused before any prompt.
            prompts_before = len(self.prompts)
            result = await client.call_tool("open_investigation", open_args)
            self.assertTrue(result.is_error)
            self.assertEqual(len(self.prompts), prompts_before)
            self.assertEqual(self.saved(), 1)

            # 7. Evidence that does not exist is refused before any prompt.
            missing_title = f"{PREFIX} missing evidence {uuid.uuid4().hex[:8]}"
            result = await client.call_tool("open_investigation", dict(
                open_args, title=missing_title,
                evidence=[{"shift_id": SHIFT, "entity_type": "job", "entity_id": "no-such-job"}]))
            self.assertTrue(result.is_error)
            self.assertEqual(len(self.prompts), prompts_before)
            self.assertEqual(self.saved(missing_title), 0)

            update = {"investigation_id": investigation["id"], "expected_title": self.title,
                      "expected_status": "open", "status": "investigating",
                      "note": "Checking the aisle near the reported positions."}

            # 8. The person declines the status change: status stays open.
            self.decisions.append("decline")
            result = await client.call_tool("update_investigation", update)
            self.assertTrue(result.is_error)
            self.assertEqual(await self._status(client, investigation["id"]), "open")

            # 9. The person approves: status changes and the prompt showed the change.
            self.decisions.append("accept")
            result = await client.call_tool("update_investigation", update)
            self.assertFalse(result.is_error, text(result))
            self.assertIn("Status: open -> investigating", self.prompts[-1])
            self.assertEqual(await self._status(client, investigation["id"]), "investigating")

            # 10. Repeating the old update is stale and refused before any prompt.
            prompts_before = len(self.prompts)
            result = await client.call_tool("update_investigation", update)
            self.assertTrue(result.is_error)
            self.assertIn("status has changed", text(result))
            self.assertEqual(len(self.prompts), prompts_before)

            # 11. A wrong title for the ID is refused before any prompt.
            result = await client.call_tool("update_investigation", dict(
                update, expected_title="Some other investigation", expected_status="investigating", status="resolved"))
            self.assertTrue(result.is_error)
            self.assertEqual(len(self.prompts), prompts_before)

            # 12. The audit trail holds both events, with the actor and the reason.
            item = (await client.call_tool("search_investigations", {"investigation_id": investigation["id"]})).structured_content["items"][0]
            events = [(e["event_type"], e.get("previous_status"), e["new_status"], e["actor"]) for e in item["events"]]
            self.assertEqual(len(events), 2)
            self.assertEqual(events[-1][1:], ("open", "investigating", INVESTIGATION_ACTOR))
            self.assertEqual([(e["entity_type"], e["entity_id"]) for e in item["evidence"]], [("robot_state_cleaned", record_id)])

            # 13. Unknown arguments are refused by the server's schema.
            result = await client.call_tool("search_investigations", {"id": investigation["id"]})
            self.assertTrue(result.is_error)

        # 14. A client that cannot show approval prompts cannot write: it fails closed.
        no_prompt_title = f"{PREFIX} no prompt {uuid.uuid4().hex[:8]}"
        async with Client(server()) as client:
            result = await client.call_tool("open_investigation", dict(open_args, title=no_prompt_title))
            self.assertTrue(result.is_error)
        self.assertEqual(self.saved(no_prompt_title), 0)

    async def _status(self, client, investigation_id: int) -> str:
        result = await client.call_tool("search_investigations", {"investigation_id": investigation_id})
        return result.structured_content["items"][0]["status"]


if __name__ == "__main__":
    unittest.main()
