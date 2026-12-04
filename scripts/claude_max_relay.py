"""Authenticated Mac-side relay from the web host to Claude Code logged into Max.

Run this on the Mac under the same OS account that completed Claude Code login.
The relay gives Claude Code a dedicated, read-only Streamable HTTP MCP config.
"""
from __future__ import annotations

import hmac
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field


NORTHGATE_MCP_URL = os.getenv("NORTHGATE_MCP_URL", "").strip()
RELAY_TOKEN = os.getenv("CLAUDE_CODE_BRIDGE_TOKEN", "")
CLAUDE_BINARY = os.getenv("CLAUDE_CODE_BINARY", "claude")
RELAY_TIMEOUT = int(os.getenv("CLAUDE_CODE_RELAY_TIMEOUT", "220"))
READ_ONLY_TOOLS = (
    "search_jobs", "search_operations", "get_job_evidence", "search_dispatch_events",
    "search_robot_states", "list_shifts", "get_shift_summary", "search_kits", "get_kit_job_references",
    "compare_shifts", "search_investigations",
)
app = FastAPI(title="Northgate Claude Max Relay", docs_url=None, redoc_url=None)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


def _mcp_config_file() -> tempfile.NamedTemporaryFile[str]:
    if not NORTHGATE_MCP_URL:
        raise RuntimeError("NORTHGATE_MCP_URL is not configured on the Mac relay")
    file = tempfile.NamedTemporaryFile(mode="w", suffix=".json", encoding="utf-8", delete=False)
    json.dump({"mcpServers": {"northgate-moroop": {"type": "http", "url": NORTHGATE_MCP_URL}}}, file)
    file.flush()
    return file


def _run_claude(question: str) -> dict[str, Any]:
    if not RELAY_TOKEN:
        raise RuntimeError("CLAUDE_CODE_BRIDGE_TOKEN is not configured on the Mac relay")
    if shutil.which(CLAUDE_BINARY) is None:
        raise RuntimeError("Claude Code CLI was not found. Install it and sign in on this Mac first.")

    config_file = _mcp_config_file()
    try:
        allowed_tools = [f"mcp__northgate-moroop__{name}" for name in READ_ONLY_TOOLS]
        command = [
            CLAUDE_BINARY, "-p", question,
            "--output-format", "json",
            "--mcp-config", config_file.name,
            "--strict-mcp-config",
            "--permission-mode", "dontAsk",
            "--allowedTools", *allowed_tools,
        ]
        try:
            completed = subprocess.run(
                command,
                cwd=Path(__file__).resolve().parents[1],
                capture_output=True,
                text=True,
                timeout=RELAY_TIMEOUT,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError("Claude Code did not finish before the relay timeout") from exc
        if completed.returncode != 0:
            # Do not return stderr verbatim; it can contain local paths or account details.
            raise RuntimeError(f"Claude Code exited with status {completed.returncode}")
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Claude Code returned malformed JSON output") from exc
        if isinstance(payload, list):
            payload = next((item for item in reversed(payload) if isinstance(item, dict) and item.get("result")), {})
        answer = payload.get("result") if isinstance(payload, dict) else None
        if not isinstance(answer, str) or not answer.strip():
            raise RuntimeError("Claude Code returned no final text answer")
        return {"answer": answer, "model": "Claude Code via Claude Max", "tool_calls": []}
    finally:
        config_file.close()
        try:
            Path(config_file.name).unlink(missing_ok=True)
        except OSError:
            pass


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "provider": "claude-code"}


@app.post("/ask")
async def ask(
    request: AskRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    expected = f"Bearer {RELAY_TOKEN}" if RELAY_TOKEN else ""
    if not authorization or not expected or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Invalid relay credentials")
    try:
        import asyncio

        return await asyncio.to_thread(_run_claude, request.question)
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
