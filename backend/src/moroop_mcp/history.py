"""History of what the web host did: questions asked and tools called directly.

Stored in PostgreSQL (schema ``host``) so it survives restarts and redeploys.
Credentials and model reasoning are never stored. The table is bounded: only
the newest HISTORY_MAX_ROWS rows are kept, and each stored tool result is
capped, so a public demo cannot grow the database without limit.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from psycopg2.extras import Json, RealDictCursor

HISTORY_MAX_ROWS = 1000
RESULT_MAX_BYTES = 64_000
ARGUMENTS_MAX_BYTES = 16_000
KINDS = {"ask", "tool_call"}
STATUSES = {"answered", "partial", "ok", "approved", "declined", "refused", "error"}

INSERT_SQL = """INSERT INTO host.history
    (created_at, kind, question, tool_name, arguments, status, answer, tool_calls, error, duration_ms, provider, model)
    VALUES (COALESCE(%s, now()), %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    RETURNING *"""
PRUNE_SQL = """DELETE FROM host.history WHERE id <= (
    SELECT id FROM host.history ORDER BY id DESC OFFSET %s LIMIT 1)"""


def bounded_json(value: Any, max_bytes: int) -> Any:
    """Return value unchanged if its JSON fits in max_bytes, else a marked preview."""
    encoded = json.dumps(value, ensure_ascii=False, default=str)
    size = len(encoded.encode("utf-8"))
    if size <= max_bytes:
        return json.loads(encoded)
    preview = encoded.encode("utf-8")[:max_bytes].decode("utf-8", errors="ignore")
    return {"truncated": True, "bytes": size, "preview": preview}


def _bounded_trace(tool_calls: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    trace = []
    for step in tool_calls or []:
        step = dict(step)
        if "result" in step:
            step["result"] = bounded_json(step["result"], RESULT_MAX_BYTES)
        if "arguments" in step:
            step["arguments"] = bounded_json(step["arguments"], ARGUMENTS_MAX_BYTES)
        trace.append(step)
    return trace


def record_call(
    db: Any, *, kind: str, status: str, question: str | None = None, tool_name: str | None = None,
    arguments: dict[str, Any] | None = None, answer: str | None = None,
    tool_calls: list[dict[str, Any]] | None = None, error: str | None = None,
    duration_ms: int | None = None, provider: str | None = None, model: str | None = None,
    started_at: datetime | None = None,
) -> dict[str, Any]:
    if kind not in KINDS:
        raise ValueError(f"Unknown history kind: {kind}")
    if status not in STATUSES:
        raise ValueError(f"Unknown history status: {status}")
    params = (
        started_at, kind, question, tool_name,
        Json(bounded_json(arguments, ARGUMENTS_MAX_BYTES)) if arguments is not None else None,
        status, answer, Json(_bounded_trace(tool_calls)), error, duration_ms, provider, model,
    )
    with db.connection(readonly=False) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(INSERT_SQL, params)
            row = dict(cursor.fetchone())
            cursor.execute(PRUNE_SQL, (HISTORY_MAX_ROWS,))
    return _serialize(row)


def recent_calls(db: Any, limit: int = 100, *, kind: str | None = None,
                 status: str | None = None) -> list[dict[str, Any]]:
    clauses, params = [], []
    if kind is not None:
        clauses.append("kind=%s")
        params.append(kind)
    if status is not None:
        clauses.append("status=%s")
        params.append(status)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(int(limit), 500)))
    rows = db.fetch_all(f"SELECT * FROM host.history {where} ORDER BY id DESC LIMIT %s", tuple(params))
    return [_serialize(row) for row in rows]


def get_call(db: Any, call_id: int) -> dict[str, Any] | None:
    row = db.fetch_one("SELECT * FROM host.history WHERE id=%s", (call_id,))
    return _serialize(row) if row else None


def _iso(value: Any) -> Any:
    return value.isoformat() if isinstance(value, datetime) else value


def _serialize(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"], "created_at": _iso(row["created_at"]), "finished_at": _iso(row["finished_at"]),
        "kind": row["kind"], "question": row["question"], "tool_name": row["tool_name"],
        "arguments": row["arguments"], "status": row["status"], "answer": row["answer"],
        "tool_calls": row["tool_calls"] or [], "error": row["error"], "duration_ms": row["duration_ms"],
        "provider": row["provider"], "model": row["model"],
    }
