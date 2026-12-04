from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable

from moroop_mcp.config import PROTOCOL_LOG_PATH


def append_protocol_message(direction: str, message: Any) -> None:
    path = Path(PROTOCOL_LOG_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "id": time.time_ns(),
        "time": datetime.now(timezone.utc).isoformat(),
        "direction": direction,
        "transport": "streamable-http",
        "message": message,
    }
    encoded = (json.dumps(event, ensure_ascii=False, default=str, separators=(",", ":")) + "\n").encode("utf-8")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(descriptor, encoded)
    finally:
        os.close(descriptor)


def recent_protocol_messages(limit: int = 200) -> list[dict[str, Any]]:
    path = Path(PROTOCOL_LOG_PATH)
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as stream:
        lines = stream.readlines()[-max(1, min(limit, 1000)):]
    result = []
    for line in lines:
        try:
            result.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return result


def mcp_tool_calls_since(since: str, limit: int = 1000) -> list[dict[str, Any]]:
    """Pair MCP tools/call request and response messages logged after a timestamp."""
    calls: list[dict[str, Any]] = []
    pending: dict[str, list[int]] = {}
    for event in recent_protocol_messages(limit):
        if str(event.get("time", "")) < since:
            continue
        message = event.get("message") or {}
        direction = event.get("direction")
        request_id = str(message.get("id")) if message.get("id") is not None else None
        if direction == "host → MCP server" and message.get("method") == "tools/call":
            params = message.get("params") or {}
            pending.setdefault(request_id or "", []).append(len(calls))
            calls.append({
                "name": params.get("name", "unknown"),
                "arguments": params.get("arguments") or {},
                "result": None,
            })
        elif direction == "MCP server → host" and request_id in pending and pending[request_id]:
            index = pending[request_id].pop(0)
            calls[index]["result"] = message.get("result") or message.get("error")
    return calls


class ProtocolWireLog:
    """ASGI wrapper that records decoded JSON-RPC request and response bodies."""

    def __init__(self, app: Callable[..., Awaitable[None]]) -> None:
        self.app = app

    async def __call__(self, scope: dict[str, Any], receive: Callable[..., Any], send: Callable[..., Any]) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_body = bytearray()
        response_body = bytearray()
        sse_pending = bytearray()
        response_headers: dict[bytes, bytes] = {}
        request_logged = False

        async def capture_receive() -> dict[str, Any]:
            nonlocal request_logged
            message = await receive()
            if message["type"] == "http.request":
                request_body.extend(message.get("body", b""))
                if not message.get("more_body", False) and not request_logged:
                    request_logged = True
                    self._log_body("host → MCP server", bytes(request_body), request=True)
            return message

        async def capture_send(message: dict[str, Any]) -> None:
            nonlocal sse_pending
            if message["type"] == "http.response.start":
                response_headers.update(dict(message.get("headers", [])))
            elif message["type"] == "http.response.body":
                body = message.get("body", b"")
                content_type = response_headers.get(b"content-type", b"").decode("latin-1")
                if "text/event-stream" in content_type:
                    sse_pending.extend(body)
                    while b"\n" in sse_pending:
                        line, _, remainder = sse_pending.partition(b"\n")
                        sse_pending = bytearray(remainder)
                        if line.startswith(b"data:"):
                            try:
                                parsed = json.loads(line[5:].strip().decode("utf-8"))
                                append_protocol_message("MCP server → host", parsed)
                            except (UnicodeDecodeError, json.JSONDecodeError):
                                continue
                else:
                    response_body.extend(body)
                if not message.get("more_body", False) and "text/event-stream" not in content_type:
                    self._log_body("MCP server → host", bytes(response_body), request=False,
                                   content_type=content_type)
            await send(message)

        await self.app(scope, capture_receive, capture_send)

    @staticmethod
    def _log_body(direction: str, body: bytes, *, request: bool, content_type: str = "") -> None:
        if not body:
            return
        try:
            if "text/event-stream" in content_type:
                messages = []
                for line in body.decode("utf-8", errors="replace").splitlines():
                    if line.startswith("data:"):
                        try:
                            messages.append(json.loads(line[5:].strip()))
                        except json.JSONDecodeError:
                            continue
            else:
                parsed = json.loads(body.decode("utf-8"))
                messages = parsed if isinstance(parsed, list) else [parsed]
            for message in messages:
                append_protocol_message(direction, message)
        except (UnicodeDecodeError, json.JSONDecodeError):
            return
