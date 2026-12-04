import json
import subprocess
import unittest
from unittest.mock import patch

from scripts import claude_max_relay as relay


class ClaudeMaxRelayTests(unittest.TestCase):
    def test_invokes_claude_with_dedicated_read_only_mcp_config(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout=json.dumps({"type": "result", "result": "There are 154 jobs."}), stderr="",
        )
        with (
            patch.object(relay, "NORTHGATE_MCP_URL", "http://100.64.0.1:8001/mcp"),
            patch.object(relay, "RELAY_TOKEN", "test-token"),
            patch.object(relay.shutil, "which", return_value="/usr/local/bin/claude"),
            patch.object(relay.subprocess, "run", return_value=completed) as run,
        ):
            result = relay._run_claude("How many jobs were recorded?")

        command = run.call_args.args[0]
        self.assertEqual(result["answer"], "There are 154 jobs.")
        self.assertIn("--strict-mcp-config", command)
        self.assertIn("--permission-mode", command)
        self.assertIn("dontAsk", command)
        self.assertIn("mcp__northgate-moroop__search_jobs", command)
        self.assertIn("mcp__northgate-moroop__search_investigations", command)
        self.assertNotIn("mcp__northgate-moroop__open_investigation", command)
        self.assertNotIn("mcp__northgate-moroop__update_investigation", command)
        config_path = command[command.index("--mcp-config") + 1]
        # The temporary file is removed even after a successful CLI call.
        import os
        self.assertFalse(os.path.exists(config_path))

    def test_rejects_missing_or_wrong_bearer_token(self):
        from fastapi import HTTPException
        from scripts.claude_max_relay import AskRequest

        async def invoke():
            with patch.object(relay, "RELAY_TOKEN", "expected-token"):
                await relay.ask(AskRequest(question="hello"), authorization="Bearer wrong-token")

        with self.assertRaises(HTTPException) as raised:
            import asyncio
            asyncio.run(invoke())
        self.assertEqual(raised.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
