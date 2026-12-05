from __future__ import annotations

import asyncio
import os
import sys
import re
import time
from datetime import datetime, timezone
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from mcp import Client

from moroop_mcp import history
from moroop_mcp.config import AI_API_KEY, AI_CONFIGURED, AI_MODEL, AI_PROVIDER, ALLOW_WRITES, INVESTIGATION_ACTOR, FRONTEND_DIST, MCP_HOST, MCP_PORT, MCP_URL, RECORD_HOST_ACTIVITY, ROOT_DIR, database_dsn
from moroop_mcp.db.pool import PostgresDatabase
from moroop_mcp.host.gateway import MCPGateway, create_mcp_client
from moroop_mcp.protocol_log import recent_protocol_messages
from moroop_mcp.services.assistant import AssistantService


class ToolCallRequest(BaseModel):
    tool_name: str = Field(min_length=1, max_length=128)
    arguments: dict[str, Any] = Field(default_factory=dict)
    user_approved: bool = False


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        question = value.strip()
        if not question:
            raise ValueError("Enter a question.")
        return question


async def _connect_to_mcp(process: asyncio.subprocess.Process, log_path: Path) -> tuple[AsyncExitStack, Client, list[Any]]:
    deadline = asyncio.get_running_loop().time() + 25
    last_error: Exception | None = None
    while asyncio.get_running_loop().time() < deadline:
        if process.returncode is not None:
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-3000:] if log_path.exists() else ""
            raise RuntimeError(f"MCP server exited before connecting. Server log:\n{tail}")
        stack = AsyncExitStack()
        client = create_mcp_client(MCP_URL)
        try:
            await stack.enter_async_context(client)
            result = await client.list_tools()
            return stack, client, list(result.tools)
        except Exception as exc:
            last_error = exc
            await stack.aclose()
            await asyncio.sleep(0.25)
    raise RuntimeError(f"Could not connect to MCP server at {MCP_URL}: {last_error}")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    log_path = ROOT_DIR / "var" / "mcp-server.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_file = log_path.open("a", encoding="utf-8")
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "uvicorn", "moroop_mcp.mcp_server.server:app",
        "--host", MCP_HOST, "--port", str(MCP_PORT),
        cwd=ROOT_DIR, env=os.environ.copy(), stdout=log_file, stderr=log_file,
    )
    app.state.mcp_process = process
    # The host's own records (history, protocol log) live in schema "host".
    app.state.database = PostgresDatabase(database_dsn(), 1, 4)
    client_stack: AsyncExitStack | None = None
    try:
        client_stack, client, initial_tools = await _connect_to_mcp(process, log_path)
        app.state.mcp_gateway = MCPGateway(client, initial_tools)
        yield
    finally:
        if client_stack is not None:
            await client_stack.aclose()
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=5)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
        log_file.close()
        app.state.database.close()


app = FastAPI(title="MoRoOp MCP Host", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "mcp": "connected"}


@app.get("/api/tools")
async def tools() -> dict[str, Any]:
    gateway: MCPGateway = app.state.mcp_gateway
    return {"tools": await gateway.list_tools(), "transport": "Streamable HTTP"}


@app.get("/api/ai/status")
async def ai_status() -> dict[str, Any]:
    return {"configured": AI_CONFIGURED, "provider": AI_PROVIDER, "model": AI_MODEL}


WRITE_TOOLS = {"open_investigation", "update_investigation"}
WRITES_DISABLED_MESSAGE = (
    "Investigation writes are disabled on this public demo, which has no login. "
    "Run the project locally to open or update investigations."
)


@app.get("/api/investigation-policy")
async def investigation_policy() -> dict[str, Any]:
    return {"actor": INVESTIGATION_ACTOR, "approval": "explicit host confirmation required",
            "writes_enabled": ALLOW_WRITES, "writes_disabled_message": None if ALLOW_WRITES else WRITES_DISABLED_MESSAGE}


@app.get("/api/logs")
async def logs(limit: int = Query(200, ge=1, le=1000), after_id: int | None = Query(None, ge=0)) -> dict[str, Any]:
    """Newest protocol messages, or only those after after_id (for polling)."""
    messages = await asyncio.to_thread(recent_protocol_messages, app.state.database, limit, after_id=after_id)
    return {"messages": messages}


@app.get("/api/history")
async def host_history(
    limit: int = Query(100, ge=1, le=500),
    kind: Literal["ask", "tool_call"] | None = None,
    status: Literal["answered", "partial", "ok", "approved", "declined", "refused", "error"] | None = None,
) -> dict[str, Any]:
    calls = await asyncio.to_thread(history.recent_calls, app.state.database, limit, kind=kind, status=status)
    return {"calls": calls}


@app.get("/api/history/{call_id}")
async def host_history_item(call_id: int) -> dict[str, Any]:
    """One history row plus the protocol messages logged while it ran."""
    call = await asyncio.to_thread(history.get_call, app.state.database, call_id)
    if call is None:
        raise HTTPException(status_code=404, detail=f"No history entry {call_id}")
    messages = await asyncio.to_thread(
        recent_protocol_messages, app.state.database, 1000,
        since=datetime.fromisoformat(call["created_at"]), until=datetime.fromisoformat(call["finished_at"]),
    )
    return {"call": call, "messages": messages}


async def _record(**fields: Any) -> None:
    """Save a history row; a history failure must never fail the user's request."""
    if not RECORD_HOST_ACTIVITY:
        return
    try:
        await asyncio.to_thread(history.record_call, app.state.database, **fields)
    except Exception as exc:  # noqa: BLE001
        print(f"history: could not record {fields.get('kind')}: {exc}", file=sys.stderr)


@app.post("/api/call")
async def call_tool(request: ToolCallRequest) -> dict[str, Any]:
    gateway: MCPGateway = app.state.mcp_gateway
    started_at = datetime.now(timezone.utc)
    started = time.perf_counter()

    async def refuse(status_code: int, detail: str, outcome: str = "refused") -> None:
        await _record(kind="tool_call", status=outcome, tool_name=request.tool_name, arguments=request.arguments,
                      error=detail, started_at=started_at, duration_ms=round((time.perf_counter() - started) * 1000))
        raise HTTPException(status_code=status_code, detail=detail)

    available = {tool["name"] for tool in await gateway.list_tools()}
    if request.tool_name not in available:
        await refuse(404, f"Unknown MCP tool: {request.tool_name}")
    write = request.tool_name in WRITE_TOOLS
    if write:
        if not ALLOW_WRITES:
            await refuse(403, WRITES_DISABLED_MESSAGE)
        if request.user_approved is not True:
            # The browser reports a declined approval dialog here, so it is
            # visible in history even though nothing reaches the MCP server.
            await refuse(400, "Not approved, so nothing was sent to the MCP server. The web host saves a change only after explicit user approval.",
                         outcome="declined")
        import json
        args = request.arguments
        if request.tool_name == "open_investigation":
            details = {"title": str(args.get("title", "")).strip(), "summary": str(args.get("summary", "")).strip(),
                       "priority": args.get("priority"),
                       "evidence": [{"shift_id": str(x.get("shift_id", "")).strip(), "entity_type": x.get("entity_type"), "entity_id": str(x.get("entity_id", "")).strip()} for x in args.get("evidence", [])],
                       "actor": INVESTIGATION_ACTOR}
        else:
            details = {"investigation_id": args.get("investigation_id"), "expected_title": args.get("expected_title"),
                       "current_status": args.get("expected_status"), "requested_status": args.get("status"),
                       "reason": str(args.get("note", "")).strip(), "actor": INVESTIGATION_ACTOR}
        grant = {"details": json.dumps(details, sort_keys=True, separators=(",", ":"))}
    else:
        grant = None
    try:
        result = await gateway.call_tool(request.tool_name, request.arguments, approval_grant=grant)
    except Exception as exc:
        await _record(kind="tool_call", status="error", tool_name=request.tool_name, arguments=request.arguments,
                      error=str(exc), started_at=started_at, duration_ms=round((time.perf_counter() - started) * 1000))
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    refused = bool(result.get("isError"))
    error_text = None
    if refused:
        error_text = " ".join(part.get("text", "") for part in result.get("content", []) if isinstance(part, dict)).strip()
    await _record(kind="tool_call", status="refused" if refused else ("approved" if write else "ok"),
                  tool_name=request.tool_name, arguments=request.arguments, error=error_text or None,
                  tool_calls=[{"name": request.tool_name, "arguments": request.arguments, "result": result}],
                  started_at=started_at, duration_ms=round((time.perf_counter() - started) * 1000))
    return {"tool": request.tool_name, "arguments": request.arguments, "result": result}


def _safe_error(exc: Exception) -> str:
    message = str(exc)
    if AI_API_KEY:
        message = message.replace(AI_API_KEY, "[redacted]")
    return message


def _provider_error(exc: Exception) -> tuple[int, str]:
    """A readable reason for a failed model request, without account details
    from the provider's raw error (which is stored in history and shown)."""
    message = _safe_error(exc)
    provider_status = getattr(exc, "status_code", None)
    if provider_status == 413 and AI_PROVIDER == "groq":
        return 413, (
            "Groq refused the request: it is larger than this account's per-minute token allowance. "
            "Try again in a minute, or ask a narrower question."
        )
    if provider_status == 429 and AI_PROVIDER == "groq":
        return 429, f"Groq rate limit reached for {AI_MODEL}. Wait for the limit to reset, then try again."
    if provider_status == 429 and AI_PROVIDER == "openrouter":
        if "upstream" in message.lower() or "provider" in message.lower():
            return 429, (
                "OpenRouter's upstream model provider is temporarily rate-limited; this usually is not an API-key issue. "
                "Retry later, or set OPENROUTER_MODEL=openrouter/free in .env and restart to let OpenRouter choose a free model."
            )
        return 429, "OpenRouter rate limit reached. Wait for the limit to reset, then try again."
    if provider_status is not None:
        body = getattr(exc, "body", None)
        reason = body.get("error", {}).get("message") if isinstance(body, dict) and isinstance(body.get("error"), dict) else None
        reason = reason or message
        return 502, f"The AI provider returned an error ({provider_status}): {re.sub(r'org_[A-Za-z0-9]+', '[account]', reason)}"
    return 502, message


@app.post("/api/ask")
async def ask(request: AskRequest) -> dict[str, Any]:
    """Run a bounded model tool loop through the connected MCP client."""
    gateway: MCPGateway = app.state.mcp_gateway
    started_at = datetime.now(timezone.utc)
    started = time.perf_counter()

    async def record_ask(status: str, **fields: Any) -> None:
        await _record(kind="ask", status=status, question=request.question, provider=AI_PROVIDER, model=AI_MODEL,
                      started_at=started_at, duration_ms=round((time.perf_counter() - started) * 1000), **fields)

    assistant = AssistantService(gateway)
    try:
        result = await assistant.ask(request.question)
    except RuntimeError as exc:
        message = _safe_error(exc)
        await record_ask("error", error=message, tool_calls=assistant.trace)
        status = 503 if "not configured" in message.lower() else 502
        raise HTTPException(status_code=status, detail=message) from exc
    except Exception as exc:
        status, detail = _provider_error(exc)
        await record_ask("error", error=detail, tool_calls=assistant.trace)
        raise HTTPException(status_code=status, detail=detail) from exc
    await record_ask("partial" if result.get("incomplete") else "answered",
                     answer=result.get("answer"), tool_calls=result.get("tool_calls"))
    return {"question": request.question, **result}


@app.get("/", include_in_schema=False)
async def frontend() -> Any:
    index = FRONTEND_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"message": "React dev server not built. Run npm run dev from frontend/."}


if FRONTEND_DIST.is_dir():
    from fastapi.staticfiles import StaticFiles

    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")
