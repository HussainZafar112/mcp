from __future__ import annotations

import asyncio
import os
import sys
import time
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from mcp import Client

from moroop_mcp.assistant_history import recent_assistant_calls, record_assistant_call
from moroop_mcp.config import AI_API_KEY, AI_CONFIGURED, AI_MODEL, AI_PROVIDER, INVESTIGATION_ACTOR, CLAUDE_CODE_BRIDGE_TOKEN, FRONTEND_DIST, MCP_HOST, MCP_PORT, MCP_URL, ROOT_DIR
from moroop_mcp.host.gateway import MCPGateway, create_mcp_client
from moroop_mcp.protocol_log import mcp_tool_calls_since, recent_protocol_messages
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


@app.get("/api/investigation-policy")
async def investigation_policy() -> dict[str, str]:
    return {"actor": INVESTIGATION_ACTOR, "approval": "explicit host confirmation required"}


@app.get("/api/logs")
async def logs(limit: int = 200) -> dict[str, Any]:
    return {"messages": recent_protocol_messages(limit)}


@app.get("/api/history")
async def assistant_history(limit: int = 100) -> dict[str, Any]:
    return {"calls": recent_assistant_calls(limit)}


@app.post("/api/call")
async def call_tool(request: ToolCallRequest) -> dict[str, Any]:
    gateway: MCPGateway = app.state.mcp_gateway
    available = {tool["name"] for tool in await gateway.list_tools()}
    if request.tool_name not in available:
        raise HTTPException(status_code=404, detail=f"Unknown MCP tool: {request.tool_name}")
    if request.tool_name in {"open_investigation", "update_investigation"}:
        if request.user_approved is not True:
            raise HTTPException(status_code=400, detail="The web host requires explicit user confirmation before changing an investigation.")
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
        return {"tool": request.tool_name, "arguments": request.arguments,
                "result": await gateway.call_tool(request.tool_name, request.arguments, approval_grant=grant)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def _safe_error(exc: Exception) -> str:
    message = str(exc)
    for secret in (AI_API_KEY, CLAUDE_CODE_BRIDGE_TOKEN):
        if secret:
            message = message.replace(secret, "[redacted]")
    return message


@app.post("/api/ask")
async def ask(request: AskRequest) -> dict[str, Any]:
    """Run a bounded model tool loop through the connected MCP client."""
    gateway: MCPGateway = app.state.mcp_gateway
    started = time.perf_counter()
    from datetime import datetime, timezone
    trace_started_at = datetime.now(timezone.utc).isoformat()
    try:
        result = await AssistantService(gateway).ask(request.question)
        if AI_PROVIDER == "claude_code":
            # Claude Code connects to the MCP endpoint directly. Recover its
            # tool evidence from the server's protocol log for the UI/history.
            result["tool_calls"] = mcp_tool_calls_since(trace_started_at)
        record_assistant_call(
            question=request.question, provider=AI_PROVIDER, model=AI_MODEL,
            status="partial" if result.get("incomplete") else "success",
            answer=result.get("answer"), tool_calls=result.get("tool_calls"),
            duration_ms=round((time.perf_counter() - started) * 1000),
        )
        return {"question": request.question, **result}
    except RuntimeError as exc:
        message = _safe_error(exc)
        record_assistant_call(
            question=request.question, provider=AI_PROVIDER, model=AI_MODEL,
            status="error", error=message, duration_ms=round((time.perf_counter() - started) * 1000),
        )
        status = 503 if AI_PROVIDER == "claude_code" or "not configured" in message.lower() else 502
        raise HTTPException(status_code=status, detail=message) from exc
    except Exception as exc:
        message = _safe_error(exc)
        record_assistant_call(
            question=request.question, provider=AI_PROVIDER, model=AI_MODEL,
            status="error", error=message, duration_ms=round((time.perf_counter() - started) * 1000),
        )
        provider_status = getattr(exc, "status_code", None)
        if provider_status == 413 and AI_PROVIDER == "groq":
            raise HTTPException(
                status_code=413,
                detail=(
                    "Groq rejected this model request because it exceeds the current account's per-minute token budget. "
                    "The host now narrows Groq's tool list and sends only structured MCP results. "
                    "Try again after the limit resets or reduce the question scope."
                ),
            ) from exc
        if provider_status == 429 and AI_PROVIDER == "groq":
            raise HTTPException(
                status_code=429,
                detail=f"Groq rate limit reached for {AI_MODEL}. Wait for the provider limit to reset, then retry. Provider detail: {message}",
            ) from exc
        if provider_status == 429 and AI_PROVIDER == "openrouter":
            detail = message
            if "upstream" in detail.lower() or "provider" in detail.lower():
                detail = (
                    "OpenRouter's upstream model provider is temporarily rate-limited; this usually is not an API-key issue. "
                    "Retry later, or set OPENROUTER_MODEL=openrouter/free in .env and restart to let OpenRouter choose a free model. "
                    f"Provider detail: {message}"
                )
            else:
                detail = f"OpenRouter rate limit reached. Wait for the limit to reset, then retry. Provider detail: {message}"
            raise HTTPException(status_code=429, detail=detail) from exc
        raise HTTPException(status_code=502, detail=message) from exc


@app.get("/", include_in_schema=False)
async def frontend() -> Any:
    index = FRONTEND_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"message": "React dev server not built. Run npm run dev from frontend/."}


if FRONTEND_DIST.is_dir():
    from fastapi.staticfiles import StaticFiles

    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")
