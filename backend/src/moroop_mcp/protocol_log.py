"""Record every JSON-RPC message between the host and the MCP server.

Messages are captured by an ASGI wrapper around the MCP server's Streamable
HTTP app and stored in PostgreSQL (host.protocol_messages) so the log survives
restarts. Writing happens on a background thread in batches: a slow or
unavailable database never delays or breaks MCP traffic (messages are dropped
with a warning instead). The table is bounded by row count and total bytes,
and a single oversized message is stored as a marked preview.
"""
from __future__ import annotations

import atexit
import json
import queue
import sys
import threading
import time
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

import psycopg2
from psycopg2.extras import Json, execute_values

from moroop_mcp.config import RECORD_HOST_ACTIVITY, database_dsn

PROTOCOL_MAX_ROWS = 5000
PROTOCOL_MAX_BYTES = 50 * 1024 * 1024
MESSAGE_MAX_BYTES = 256 * 1024
PRUNE_EVERY = 100
QUEUE_MAX = 10_000
TRANSPORT = "streamable-http"

INSERT_SQL = """INSERT INTO host.protocol_messages
    (logged_at, direction, method, rpc_id, size_bytes, truncated, message) VALUES %s"""
PRUNE_BY_ROWS_SQL = """DELETE FROM host.protocol_messages WHERE id <= (
    SELECT id FROM host.protocol_messages ORDER BY id DESC OFFSET %s LIMIT 1)"""
PRUNE_BY_BYTES_SQL = """DELETE FROM host.protocol_messages WHERE id < (
    SELECT min(id) FROM (
        SELECT id, sum(size_bytes) OVER (ORDER BY id DESC) AS newer_bytes
        FROM host.protocol_messages) AS sized
    WHERE newer_bytes <= %s)"""


def describe_message(direction: str, message: Any) -> dict[str, Any]:
    """Build the stored row for one JSON-RPC message, capping its size."""
    encoded = json.dumps(message, ensure_ascii=False, default=str)
    size = len(encoded.encode("utf-8"))
    method = message.get("method") if isinstance(message, dict) else None
    rpc_id = message.get("id") if isinstance(message, dict) else None
    truncated = size > MESSAGE_MAX_BYTES
    if truncated:
        preview = encoded.encode("utf-8")[:MESSAGE_MAX_BYTES].decode("utf-8", errors="ignore")
        stored: Any = {"truncated": True, "bytes": size, "method": method, "id": rpc_id, "preview": preview}
    else:
        stored = json.loads(encoded)
    return {
        "logged_at": datetime.now(timezone.utc), "direction": direction,
        "method": method if isinstance(method, str) else None,
        "rpc_id": None if rpc_id is None else str(rpc_id),
        "size_bytes": size, "truncated": truncated, "message": stored,
    }


class ProtocolLogWriter:
    """Background, batching writer for protocol messages."""

    def __init__(self, connect: Callable[[], Any] | None = None) -> None:
        self._connect = connect or (lambda: psycopg2.connect(database_dsn()))
        self._queue: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=QUEUE_MAX)
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._since_prune = PRUNE_EVERY  # prune once on the first batch
        self.dropped = 0

    def append(self, direction: str, message: Any) -> None:
        try:
            self._queue.put_nowait(describe_message(direction, message))
        except queue.Full:
            self.dropped += 1
            return
        self._ensure_thread()

    def flush(self, timeout: float = 5.0) -> bool:
        """Wait until every queued message has been written (or dropped)."""
        deadline = time.monotonic() + timeout
        while self._queue.unfinished_tasks and time.monotonic() < deadline:
            time.sleep(0.02)
        return not self._queue.unfinished_tasks

    def _ensure_thread(self) -> None:
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._run, name="protocol-log-writer", daemon=True)
                self._thread.start()

    def _run(self) -> None:
        connection = None
        while True:
            batch = [self._queue.get()]
            while len(batch) < 200:
                try:
                    batch.append(self._queue.get_nowait())
                except queue.Empty:
                    break
            try:
                if connection is None or connection.closed:
                    connection = self._connect()
                    connection.autocommit = True
                self._write(connection, batch)
            except Exception as exc:  # never let logging break MCP traffic
                self.dropped += len(batch)
                print(f"protocol log: dropped {len(batch)} message(s): {exc}", file=sys.stderr)
                try:
                    if connection is not None:
                        connection.close()
                except Exception:
                    pass
                connection = None
                time.sleep(1)
            finally:
                for _ in batch:
                    self._queue.task_done()

    def _write(self, connection: Any, batch: list[dict[str, Any]]) -> None:
        rows = [(row["logged_at"], row["direction"], row["method"], row["rpc_id"],
                 row["size_bytes"], row["truncated"], Json(row["message"])) for row in batch]
        with connection.cursor() as cursor:
            execute_values(cursor, INSERT_SQL, rows)
            self._since_prune += len(rows)
            if self._since_prune >= PRUNE_EVERY:
                cursor.execute(PRUNE_BY_ROWS_SQL, (PROTOCOL_MAX_ROWS,))
                cursor.execute(PRUNE_BY_BYTES_SQL, (PROTOCOL_MAX_BYTES,))
                self._since_prune = 0


_writer = ProtocolLogWriter()
atexit.register(_writer.flush, 2.0)


def append_protocol_message(direction: str, message: Any) -> None:
    if RECORD_HOST_ACTIVITY:
        _writer.append(direction, message)


def recent_protocol_messages(db: Any, limit: int = 200, *, after_id: int | None = None,
                             since: datetime | None = None, until: datetime | None = None) -> list[dict[str, Any]]:
    """Return messages oldest first: the newest `limit`, or those after `after_id`."""
    limit = max(1, min(int(limit), 1000))
    clauses, params = [], []
    if after_id is not None:
        clauses.append("id > %s")
        params.append(after_id)
    if since is not None:
        clauses.append("logged_at >= %s")
        params.append(since)
    if until is not None:
        clauses.append("logged_at <= %s")
        params.append(until)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    # After an id, read forwards; otherwise take the newest rows.
    order = "ASC" if after_id is not None else "DESC"
    rows = db.fetch_all(
        f"SELECT * FROM host.protocol_messages {where} ORDER BY id {order} LIMIT %s", (*params, limit),
    )
    rows.sort(key=lambda row: row["id"])
    return [{
        "id": row["id"], "time": row["logged_at"].isoformat(), "direction": row["direction"],
        "transport": TRANSPORT, "method": row["method"], "rpc_id": row["rpc_id"],
        "size_bytes": row["size_bytes"], "truncated": row["truncated"], "message": row["message"],
    } for row in rows]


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
