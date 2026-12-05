from __future__ import annotations

from typing import Any

from psycopg2.extras import RealDictCursor

from moroop_mcp.db.pool import PostgresDatabase


EVIDENCE_TABLES = {
    "job": ("jobs", False),
    "operation": ("operations", False),
    "dispatch_event": ("dispatch_events", False),
    "robot_state_cleaned": ("robot_state_cleaned", True),
    "robot_state_raw": ("robot_state_raw", True),
}


def _exists(cursor: Any, shift_id: str, entity_type: str, entity_id: str) -> bool:
    table_info = EVIDENCE_TABLES.get(entity_type)
    if table_info is None:
        raise ValueError("Unsupported evidence entity_type")
    table, integer_id = table_info
    if integer_id:
        try:
            key: Any = int(entity_id)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{entity_type} evidence ID must be an integer") from exc
        query = f"SELECT 1 FROM moroop.{table} WHERE shift_id=%s AND id=%s"
    else:
        key = entity_id
        query = f"SELECT 1 FROM moroop.{table} WHERE shift_id=%s AND id=%s"
    cursor.execute(query, (shift_id, key))
    return cursor.fetchone() is not None


def validate_evidence(db: PostgresDatabase, evidence: list[dict[str, str]]) -> None:
    for item in evidence:
        table_info = EVIDENCE_TABLES.get(item["entity_type"])
        if table_info is None:
            raise ValueError("Unsupported evidence entity_type")
        table, integer_id = table_info
        if integer_id:
            try:
                entity_id: Any = int(item["entity_id"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{item['entity_type']} evidence ID must be an integer") from exc
        else:
            entity_id = item["entity_id"]
        if db.fetch_one(
            f"SELECT 1 AS found FROM moroop.{table} WHERE shift_id=%s AND id=%s",
            (item["shift_id"], entity_id),
        ) is None:
            raise ValueError(
                f"No {item['entity_type']} {item['entity_id']} exists in shift {item['shift_id']}"
            )


ACTIVE_STATUSES = ("open", "investigating")
DUPLICATE_SQL = (
    "SELECT i.id, i.status FROM moroop.investigations i "
    "WHERE i.status IN ('open','investigating') AND ("
    " lower(btrim(i.title)) = lower(btrim(%s))"
    " OR (SELECT array_agg(e.shift_id || '|' || e.entity_type || '|' || e.entity_id)"
    "     FROM moroop.investigation_evidence e WHERE e.investigation_id = i.id) @> %s::text[]"
    " AND (SELECT array_agg(e.shift_id || '|' || e.entity_type || '|' || e.entity_id)"
    "     FROM moroop.investigation_evidence e WHERE e.investigation_id = i.id) <@ %s::text[]"
    ") ORDER BY i.id LIMIT 1"
)


def _evidence_keys(evidence: list[dict[str, str]]) -> list[str]:
    return [f"{item['shift_id']}|{item['entity_type']}|{item['entity_id']}" for item in evidence]


def _duplicate_message(row: dict[str, Any]) -> str:
    return (
        f"Investigation {row['id']} is already {row['status']} with the same title or the same evidence links. "
        "Update that investigation instead of opening a duplicate."
    )


def find_active_duplicate(db: PostgresDatabase, title: str, evidence: list[dict[str, str]]) -> None:
    """Refuse a new investigation that repeats an active one's title or exact evidence set."""
    keys = _evidence_keys(evidence)
    row = db.fetch_one(DUPLICATE_SQL, (title, keys, keys))
    if row is not None:
        raise ValueError(_duplicate_message(row))


def open_investigation(
    db: PostgresDatabase, *, title: str, summary: str, priority: str,
    evidence: list[dict[str, str]], created_by: str,
) -> dict[str, Any]:
    with db.connection(readonly=False) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            # Serialise opens so two identical requests cannot both pass the
            # duplicate check; the lock is released when the transaction ends.
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("moroop.open_investigation",))
            keys = _evidence_keys(evidence)
            cursor.execute(DUPLICATE_SQL, (title, keys, keys))
            duplicate = cursor.fetchone()
            if duplicate is not None:
                raise ValueError(_duplicate_message(duplicate))
            for item in evidence:
                if not _exists(cursor, item["shift_id"], item["entity_type"], item["entity_id"]):
                    raise ValueError(
                        f"No {item['entity_type']} {item['entity_id']} exists in shift {item['shift_id']}"
                    )
            cursor.execute(
                "INSERT INTO moroop.investigations (title,summary,priority,created_by) "
                "VALUES (%s,%s,%s,%s) RETURNING id,title,summary,priority,status,created_by,created_at,updated_at",
                (title, summary, priority, created_by),
            )
            investigation = dict(cursor.fetchone())
            for item in evidence:
                cursor.execute(
                    "INSERT INTO moroop.investigation_evidence (investigation_id,shift_id,entity_type,entity_id) "
                    "VALUES (%s,%s,%s,%s)",
                    (investigation["id"], item["shift_id"], item["entity_type"], item["entity_id"]),
                )
            cursor.execute(
                "INSERT INTO moroop.investigation_events "
                "(investigation_id,event_type,previous_status,new_status,note,actor) VALUES (%s,'opened',NULL,'open',%s,%s)",
                (investigation["id"], summary, created_by),
            )
            return {"investigation": investigation, "evidence": evidence,
                    "events": [{"event_type": "opened", "new_status": "open", "note": summary, "actor": created_by}]}


def get_investigation(db: PostgresDatabase, investigation_id: int) -> dict[str, Any] | None:
    item = db.fetch_one(
        "SELECT id,title,summary,priority,status,created_by,created_at,updated_at "
        "FROM moroop.investigations WHERE id=%s", (investigation_id,),
    )
    if item is None:
        return None
    item["evidence"] = db.fetch_all(
        "SELECT shift_id,entity_type,entity_id,linked_at FROM moroop.investigation_evidence "
        "WHERE investigation_id=%s ORDER BY linked_at,entity_type,entity_id", (investigation_id,),
    )
    item["events"] = db.fetch_all(
        "SELECT event_type,previous_status,new_status,note,actor,created_at "
        "FROM moroop.investigation_events WHERE investigation_id=%s ORDER BY created_at,id",
        (investigation_id,),
    )
    return item


def update_investigation(
    db: PostgresDatabase, *, investigation_id: int, expected_title: str, expected_status: str,
    status: str, note: str, actor: str,
) -> dict[str, Any]:
    with db.connection(readonly=False) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT title,status FROM moroop.investigations WHERE id=%s FOR UPDATE",
                (investigation_id,),
            )
            current = cursor.fetchone()
            if current is None:
                raise ValueError(f"Investigation {investigation_id} was not found")
            if current["title"] != expected_title:
                raise ValueError("Investigation title changed after approval was requested; review it and retry")
            previous_status = current["status"]
            if previous_status != expected_status:
                raise ValueError("Investigation status changed after approval was requested; review it and retry")
            if previous_status == status:
                raise ValueError(f"Investigation {investigation_id} is already {status}")
            cursor.execute(
                "UPDATE moroop.investigations SET status=%s,updated_at=now() WHERE id=%s "
                "RETURNING id,title,summary,priority,status,created_by,created_at,updated_at",
                (status, investigation_id),
            )
            investigation = dict(cursor.fetchone())
            cursor.execute(
                "INSERT INTO moroop.investigation_events "
                "(investigation_id,event_type,previous_status,new_status,note,actor) "
                "VALUES (%s,'status_changed',%s,%s,%s,%s) "
                "RETURNING event_type,previous_status,new_status,note,actor,created_at",
                (investigation_id, previous_status, status, note, actor),
            )
            event = dict(cursor.fetchone())
            return {"investigation": investigation, "event": event}


def search_investigations(
    db: PostgresDatabase, *, priority: str | None, shift_id: str | None,
    limit: int, offset: int, status: str | None = None, investigation_id: int | None = None,
) -> dict[str, Any]:
    clauses, values = [], []
    if investigation_id is not None:
        clauses.append("i.id=%s")
        values.append(investigation_id)
    if status is not None:
        clauses.append("i.status=%s")
        values.append(status)
    if priority is not None:
        clauses.append("i.priority=%s")
        values.append(priority)
    if shift_id is not None:
        clauses.append("EXISTS (SELECT 1 FROM moroop.investigation_evidence e WHERE e.investigation_id=i.id AND e.shift_id=%s)")
        values.append(shift_id)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    total = db.fetch_one("SELECT count(*) AS total FROM moroop.investigations i" + where, tuple(values))["total"]
    items = db.fetch_all(
        "SELECT i.id,i.title,i.summary,i.priority,i.status,i.created_by,i.created_at,i.updated_at "
        "FROM moroop.investigations i" + where + " ORDER BY i.updated_at DESC,i.id DESC LIMIT %s OFFSET %s",
        (*values, limit, offset),
    )
    for item in items:
        item["evidence"] = db.fetch_all(
            "SELECT shift_id,entity_type,entity_id,linked_at FROM moroop.investigation_evidence "
            "WHERE investigation_id=%s ORDER BY linked_at,entity_type,entity_id", (item["id"],),
        )
        item["events"] = db.fetch_all(
            "SELECT event_type,previous_status,new_status,note,actor,created_at FROM moroop.investigation_events "
            "WHERE investigation_id=%s ORDER BY created_at,id", (item["id"],),
        )
    return {"items": items, "page": {"limit": limit, "offset": offset, "total": total,
            "has_more": offset + len(items) < total}}
