"""Local, append-only history of model-backed requests (no credentials/reasoning)."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from moroop_mcp.config import ASSISTANT_HISTORY_PATH


def record_assistant_call(
    *, question: str, provider: str, model: str, status: str,
    answer: str | None = None, tool_calls: list[dict[str, Any]] | None = None,
    error: str | None = None, duration_ms: int | None = None,
    path: Path = ASSISTANT_HISTORY_PATH,
) -> dict[str, Any]:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.execute("""CREATE TABLE IF NOT EXISTS assistant_calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                question TEXT NOT NULL,
                provider TEXT NOT NULL,
                model TEXT NOT NULL,
                status TEXT NOT NULL,
                answer TEXT,
                tool_calls_json TEXT NOT NULL,
                error TEXT,
                duration_ms INTEGER
            )""")
            cursor = connection.execute(
                """INSERT INTO assistant_calls
                   (created_at, question, provider, model, status, answer, tool_calls_json, error, duration_ms)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (datetime.now(timezone.utc).isoformat(), question, provider, model, status,
                 answer, json.dumps(tool_calls or [], ensure_ascii=False, default=str), error, duration_ms),
            )
            call_id = cursor.lastrowid
    return get_assistant_call(call_id, path=path)  # type: ignore[arg-type]


def get_assistant_call(call_id: int, *, path: Path = ASSISTANT_HISTORY_PATH) -> dict[str, Any] | None:
    path = Path(path)
    if not path.exists():
        return None
    with closing(sqlite3.connect(path)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute("SELECT * FROM assistant_calls WHERE id = ?", (call_id,)).fetchone()
    return _serialize(row) if row else None


def recent_assistant_calls(limit: int = 100, *, path: Path = ASSISTANT_HISTORY_PATH) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.exists():
        return []
    with closing(sqlite3.connect(path)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT * FROM assistant_calls ORDER BY id DESC LIMIT ?",
            (max(1, min(int(limit), 500)),),
        ).fetchall()
    return [_serialize(row) for row in rows]


def _serialize(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"], "created_at": row["created_at"], "question": row["question"],
        "provider": row["provider"], "model": row["model"], "status": row["status"],
        "answer": row["answer"], "tool_calls": json.loads(row["tool_calls_json"]),
        "error": row["error"], "duration_ms": row["duration_ms"],
    }
