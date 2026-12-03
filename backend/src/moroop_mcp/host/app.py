from __future__ import annotations

import asyncio
import os
import sys
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from mcp import Client

from moroop_mcp.config import FRONTEND_DIST, MCP_HOST, MCP_PORT, MCP_URL, ROOT_DIR
from moroop_mcp.host.gateway import MCPGateway
from moroop_mcp.protocol_log import recent_protocol_messages


class ToolCallRequest(BaseModel):
    tool_name: str = Field(min_length=1, max_length=128)
    arguments: dict[str, Any] = Field(default_factory=dict)


class AskRequest(ToolCallRequest):
    question: str = Field(min_length=1, max_length=2000)


async def _connect_to_mcp(process: asyncio.subprocess.Process, log_path: Path) -> tuple[AsyncExitStack, Client, list[Any]]:
    deadline = asyncio.get_running_loop().time() + 25
    last_error: Exception | None = None
    while asyncio.get_running_loop().time() < deadline:
        if process.returncode is not None:
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-3000:] if log_path.exists() else ""
            raise RuntimeError(f"MCP server exited before connecting. Server log:\n{tail}")
        stack = AsyncExitStack()
        client = Client(MCP_URL)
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


@app.get("/api/logs")
async def logs(limit: int = 200) -> dict[str, Any]:
    return {"messages": recent_protocol_messages(limit)}


@app.post("/api/call")
async def call_tool(request: ToolCallRequest) -> dict[str, Any]:
    gateway: MCPGateway = app.state.mcp_gateway
    available = {tool["name"] for tool in await gateway.list_tools()}
    if request.tool_name not in available:
        raise HTTPException(status_code=404, detail=f"Unknown MCP tool: {request.tool_name}")
    try:
        return {"tool": request.tool_name, "arguments": request.arguments,
                "result": await gateway.call_tool(request.tool_name, request.arguments)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/ask")
async def ask(request: AskRequest) -> dict[str, Any]:
    """Transparent host path: pass the question and chosen MCP tool to the server."""
    gateway: MCPGateway = app.state.mcp_gateway
    available = {tool["name"] for tool in await gateway.list_tools()}
    if request.tool_name not in available:
        raise HTTPException(status_code=404, detail=f"Unknown MCP tool: {request.tool_name}")
    try:
        result = await gateway.call_tool(request.tool_name, request.arguments)
        return {"question": request.question, "tool": request.tool_name,
                "arguments": request.arguments, "answer": result}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/", include_in_schema=False)
async def frontend() -> Any:
    index = FRONTEND_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"message": "React dev server not built. Run npm run dev from frontend/."}


if FRONTEND_DIST.is_dir():
    from fastapi.staticfiles import StaticFiles

    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")
