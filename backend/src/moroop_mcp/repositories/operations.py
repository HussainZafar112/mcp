from __future__ import annotations

from datetime import datetime
from typing import Any

from moroop_mcp.db.pool import PostgresDatabase


def _page(
    db: PostgresDatabase, base_sql: str, count_sql: str, params: tuple[Any, ...],
    limit: int, offset: int, *, sort_column: str = "created_at", sort_order: str = "asc",
) -> dict[str, Any]:
    total = db.fetch_one(count_sql, params)["total"]
    # sort_column is selected from a repository allowlist; values remain bound.
    direction = "DESC" if sort_order == "desc" else "ASC"
    items = db.fetch_all(
        base_sql + f" ORDER BY {sort_column} {direction} NULLS LAST, shift_id, id LIMIT %s OFFSET %s",
        (*params, limit, offset),
    )
    return {"items": items, "page": {"limit": limit, "offset": offset, "total": total, "has_more": offset + len(items) < total}}


def search_jobs(
    db: PostgresDatabase,
    *,
    shift_id: str | None,
    job_id: str | None,
    state: str | None,
    outcome: str | None,
    job_type: str | None,
    kit_id: str | None,
    released_from: datetime | None,
    released_to: datetime | None,
    due_from: datetime | None,
    due_to: datetime | None,
    termination_reason: str | None,
    late: bool | None,
    sort_by: str,
    sort_order: str,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    filters: list[tuple[str, str, Any]] = [
        ("shift_id", "=", shift_id), ("id", "=", job_id), ("state", "=", state), ("outcome", "=", outcome),
        ("payload->>'job_type'", "=", job_type), ("payload->>'kit_id'", "=", kit_id),
        ("release_date", ">=", released_from), ("release_date", "<=", released_to),
        ("due_date", ">=", due_from), ("due_date", "<=", due_to),
        ("termination_reason", "=", termination_reason),
    ]
    # Operators are fixed by this function; values always remain bound parameters.
    clauses = []
    values: list[Any] = []
    for column, operator, value in filters:
        if value is None:
            continue
        clauses.append(f"{column} {operator} %s")
        values.append(value)
    if late is True:
        clauses.append("due_date IS NOT NULL AND finish_time IS NOT NULL AND finish_time > due_date")
    elif late is False:
        clauses.append("due_date IS NOT NULL AND finish_time IS NOT NULL AND finish_time <= due_date")
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    select = (
        "SELECT shift_id,id,created_at,state,outcome,termination_reason,release_date,"
        "start_time,due_date,finish_time,payload FROM moroop.jobs" + where
    )
    count = "SELECT count(*) AS total FROM moroop.jobs" + where
    sort_columns = {
        "created_at": "created_at", "release_date": "release_date", "due_date": "due_date",
        "start_time": "start_time", "finish_time": "finish_time", "state": "state", "outcome": "outcome",
    }
    return _page(db, select, count, tuple(values), limit, offset,
                 sort_column=sort_columns[sort_by], sort_order=sort_order)


def search_operations(
    db: PostgresDatabase,
    *,
    shift_id: str | None,
    job_id: str | None,
    state: str | None,
    outcome: str | None,
    min_priority: int | None,
    min_retry_count: int | None,
    goal: str | None,
    created_from: datetime | None,
    created_to: datetime | None,
    started_from: datetime | None,
    started_to: datetime | None,
    finished_from: datetime | None,
    finished_to: datetime | None,
    termination_reason: str | None,
    sort_by: str,
    sort_order: str,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    clauses, values = [], []
    for column, value in (("shift_id", shift_id), ("job_id", job_id), ("state", state), ("outcome", outcome)):
        if value is not None:
            clauses.append(f"{column} = %s")
            values.append(value)
    for column, value in (("priority", min_priority), ("retry_count", min_retry_count)):
        if value is not None:
            clauses.append(f"{column} >= %s")
            values.append(value)
    for column, lower, upper in (
        ("created_at", created_from, created_to), ("start_time", started_from, started_to),
        ("finish_time", finished_from, finished_to),
    ):
        if lower is not None:
            clauses.append(f"{column} >= %s")
            values.append(lower)
        if upper is not None:
            clauses.append(f"{column} <= %s")
            values.append(upper)
    if goal is not None:
        clauses.append("payload->>'goal' = %s")
        values.append(goal)
    if termination_reason is not None:
        clauses.append("termination_reason = %s")
        values.append(termination_reason)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    select = (
        "SELECT shift_id,id,created_at,job_id,priority,state,outcome,termination_reason,"
        "retry_count,start_time,finish_time,payload,dependencies FROM moroop.operations" + where
    )
    count = "SELECT count(*) AS total FROM moroop.operations" + where
    sort_columns = {"created_at": "created_at", "start_time": "start_time", "finish_time": "finish_time",
                    "priority": "priority", "retry_count": "retry_count"}
    return _page(db, select, count, tuple(values), limit, offset,
                 sort_column=sort_columns[sort_by], sort_order=sort_order)


def get_job_evidence(db: PostgresDatabase, shift_id: str, job_id: str, event_limit: int) -> dict[str, Any]:
    job = db.fetch_one(
        "SELECT shift_id,id,created_at,state,outcome,termination_reason,release_date,start_time,due_date,finish_time,payload "
        "FROM moroop.jobs WHERE shift_id=%s AND id=%s", (shift_id, job_id),
    )
    if job is None:
        return {"found": False, "shift_id": shift_id, "job_id": job_id}
    operations = db.fetch_all(
        "SELECT shift_id,id,created_at,job_id,priority,state,outcome,termination_reason,retry_count,"
        "start_time,finish_time,payload,dependencies FROM moroop.operations "
        "WHERE shift_id=%s AND job_id=%s ORDER BY COALESCE(start_time,created_at),id",
        (shift_id, job_id),
    )
    operation_ids = [row["id"] for row in operations]
    events: list[dict[str, Any]] = []
    if operation_ids:
        events = db.fetch_all(
            "SELECT shift_id,id,created_at,event_type,operation_id,changes,meta_data FROM moroop.dispatch_events WHERE shift_id=%s "
            "AND operation_id = ANY(%s::text[]) ORDER BY created_at,id LIMIT %s",
            (shift_id, operation_ids, event_limit + 1),
        )
    events_truncated = len(events) > event_limit
    events = events[:event_limit]
    return {
        "found": True,
        "shift_id": shift_id,
        "job_id": job_id,
        "job": job,
        "operations": operations,
        "dispatch_events": events,
        "event_limit": event_limit,
        "events_truncated": events_truncated,
    }


def search_dispatch_events(
    db: PostgresDatabase,
    *,
    shift_id: str | None,
    operation_id: str | None,
    event_type: str | None,
    from_time: datetime | None,
    to_time: datetime | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    clauses, values = [], []
    for column, value in (("shift_id", shift_id), ("operation_id", operation_id), ("event_type", event_type)):
        if value is not None:
            clauses.append(f"{column} = %s")
            values.append(value)
    for column, value, operator in (("created_at", from_time, ">="), ("created_at", to_time, "<=")):
        if value is not None:
            clauses.append(f"{column} {operator} %s")
            values.append(value)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    select = (
        "SELECT shift_id,id,created_at,event_type,operation_id,changes,meta_data "
        "FROM moroop.dispatch_events" + where
    )
    count = "SELECT count(*) AS total FROM moroop.dispatch_events" + where
    return _page(db, select, count, tuple(values), limit, offset)


def search_robot_states(
    db: PostgresDatabase,
    *,
    source: str,
    shift_id: str | None,
    state: str | None,
    stuck_reason: str | None,
    position_id: int | None,
    navigating_to_position_id: int | None,
    is_robot_charging: bool | None,
    battery_sensor: str | None,
    charge_below: int | None,
    from_time: datetime | None,
    to_time: datetime | None,
    include_diagnostics: bool,
    limit: int,
    offset: int,
    sort_by: str,
    sort_order: str,
) -> dict[str, Any]:
    # `source` and the selected battery column are closed allowlists, never SQL input.
    table = {"cleaned": "robot_state_cleaned", "raw": "robot_state_raw"}[source]
    clauses, values = [], []
    for column, value in (("shift_id", shift_id), ("state", state), ("stuck_reason", stuck_reason),
                          ("current_position_id", position_id), ("navigating_to_position_id", navigating_to_position_id),
                          ("is_robot_charging", is_robot_charging)):
        if value is not None:
            clauses.append(f"{column} = %s")
            values.append(value)
    if from_time is not None:
        clauses.append("created_at >= %s")
        values.append(from_time)
    if to_time is not None:
        clauses.append("created_at <= %s")
        values.append(to_time)
    if battery_sensor and charge_below is not None:
        battery_column = {"tl": "tl_charge_state", "tr": "tr_charge_state", "bl": "bl_charge_state", "br": "br_charge_state"}[battery_sensor]
        clauses.append(f"{battery_column} < %s")
        values.append(charge_below)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    diagnostic_column = ",diagnostics" if include_diagnostics else ""
    select = (
        "SELECT shift_id,id,created_at,operating_mode,state,stuck_reason,pos_x,pos_y,pos_theta,"
        "velocity_x,velocity_y,velocity_omega,current_position_id,navigating_to_position_id,"
        "last_navigated_position_id,next_goal_timestamp,tl_charge_state,tr_charge_state,"
        "bl_charge_state,br_charge_state,is_robot_charging,tl_charging,tr_charging,bl_charging,"
        "br_charging,robot_uptime" + diagnostic_column + f" FROM moroop.{table}" + where
    )
    count = f"SELECT count(*) AS total FROM moroop.{table}" + where
    sort_columns = {
        "created_at": "created_at", "tl_charge_state": "tl_charge_state", "tr_charge_state": "tr_charge_state",
        "bl_charge_state": "bl_charge_state", "br_charge_state": "br_charge_state",
        "robot_uptime": "robot_uptime", "current_position_id": "current_position_id",
    }
    return _page(db, select, count, tuple(values), limit, offset,
                 sort_column=sort_columns[sort_by], sort_order=sort_order)


def get_shift_summary(db: PostgresDatabase, shift_id: str) -> dict[str, Any]:
    existence = db.fetch_one("SELECT count(*) AS total FROM moroop.jobs WHERE shift_id=%s", (shift_id,))
    if existence["total"] == 0:
        return {"found": False, "shift_id": shift_id}

    def grouped(table: str, field: str) -> list[dict[str, Any]]:
        # Table and field arguments are internal constants at each call site.
        return db.fetch_all(
            f"SELECT {field} AS value,count(*) AS count FROM moroop.{table} "
            f"WHERE shift_id=%s GROUP BY {field} ORDER BY count DESC,value",
            (shift_id,),
        )

    counts = {}
    for table in ("jobs", "operations", "dispatch_events", "robot_state_cleaned"):
        counts[table] = db.fetch_one(f"SELECT count(*) AS total FROM moroop.{table} WHERE shift_id=%s", (shift_id,))["total"]
    bounds = db.fetch_one(
        "SELECT min(created_at) AS observed_start_utc,max(created_at) AS observed_end_utc "
        "FROM moroop.robot_state_cleaned WHERE shift_id=%s", (shift_id,),
    )
    return {
        "found": True,
        "shift_id": shift_id,
        "record_counts": counts,
        "job_outcomes": grouped("jobs", "outcome"),
        "job_states": grouped("jobs", "state"),
        "operation_outcomes": grouped("operations", "outcome"),
        "operation_states": grouped("operations", "state"),
        "dispatch_event_types": grouped("dispatch_events", "event_type"),
        "robot_states": grouped("robot_state_cleaned", "state"),
        "robot_stuck_reasons": grouped("robot_state_cleaned", "stuck_reason"),
        "telemetry_window_utc": bounds,
    }


def list_shifts(db: PostgresDatabase) -> dict[str, Any]:
    """List observed shift keys and data bounds, never implying scheduled shift times."""
    tables = ("jobs", "operations", "dispatch_events", "robot_state_raw", "robot_state_cleaned")
    ids = " UNION ".join(f"SELECT shift_id FROM moroop.{table}" for table in tables)
    count_parts = [
        "SELECT shift_id, count(*) AS n, 'jobs' AS kind FROM moroop.jobs GROUP BY shift_id",
        "SELECT shift_id, count(*) AS n, 'operations' AS kind FROM moroop.operations GROUP BY shift_id",
        "SELECT shift_id, count(*) AS n, 'dispatch_events' AS kind FROM moroop.dispatch_events GROUP BY shift_id",
        "SELECT shift_id, count(*) AS n, 'robot_state_raw' AS kind FROM moroop.robot_state_raw GROUP BY shift_id",
        "SELECT shift_id, count(*) AS n, 'robot_state_cleaned' AS kind FROM moroop.robot_state_cleaned GROUP BY shift_id",
    ]
    bounds_parts = [f"SELECT shift_id, created_at FROM moroop.{table} WHERE created_at IS NOT NULL" for table in tables]
    rows = db.fetch_all(
        "WITH shift_ids AS (" + ids + "), counts AS (" + " UNION ALL ".join(count_parts) + "), "
        "count_totals AS (SELECT shift_id, "
        "sum(n) FILTER (WHERE kind='jobs') AS jobs, "
        "sum(n) FILTER (WHERE kind='operations') AS operations, "
        "sum(n) FILTER (WHERE kind='dispatch_events') AS dispatch_events, "
        "sum(n) FILTER (WHERE kind='robot_state_raw') AS robot_state_raw, "
        "sum(n) FILTER (WHERE kind='robot_state_cleaned') AS robot_state_cleaned "
        "FROM counts GROUP BY shift_id), "
        "time_rows AS (" + " UNION ALL ".join(bounds_parts) + "), "
        "time_bounds AS (SELECT shift_id,min(created_at) AS observed_start_utc,max(created_at) AS observed_end_utc "
        "FROM time_rows GROUP BY shift_id) "
        "SELECT s.shift_id, c.jobs, c.operations, c.dispatch_events, c.robot_state_raw, c.robot_state_cleaned, "
        "b.observed_start_utc,b.observed_end_utc FROM shift_ids s "
        "LEFT JOIN count_totals c USING (shift_id) LEFT JOIN time_bounds b USING (shift_id) ORDER BY s.shift_id"
    )
    return {
        "shifts": [
            {
                "shift_id": row["shift_id"],
                "record_counts": {
                    key: int(row[key] or 0) for key in
                    ("jobs", "operations", "dispatch_events", "robot_state_raw", "robot_state_cleaned")
                },
                "observed_window": {
                    "observed_start_utc": row["observed_start_utc"],
                    "observed_end_utc": row["observed_end_utc"],
                },
            }
            for row in rows
        ],
        "time_basis": "UTC",
        "window_note": "Bounds are the earliest/latest recorded created_at timestamps across operational tables, not scheduled shift boundaries.",
    }


def search_kits(
    db: PostgresDatabase, *, kit_id: str | None, color: str | None, size: str | None,
    min_quantity: int | None, limit: int, offset: int,
) -> dict[str, Any]:
    clauses, values = [], []
    for column, value in (("kit_id", kit_id), ("color", color), ("size", size)):
        if value is not None:
            clauses.append(f"{column} = %s")
            values.append(value)
    if min_quantity is not None:
        clauses.append("quantity >= %s")
        values.append(min_quantity)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    total = db.fetch_one("SELECT count(*) AS total FROM moroop.kits" + where, tuple(values))["total"]
    items = db.fetch_all(
        "SELECT kit_id,color,size,quantity FROM moroop.kits" + where
        + " ORDER BY kit_id,color,size LIMIT %s OFFSET %s",
        (*values, limit, offset),
    )
    return {"items": items, "page": {"limit": limit, "offset": offset, "total": total,
            "has_more": offset + len(items) < total}}


def get_kit_references(db: PostgresDatabase, kit_id: str) -> dict[str, Any]:
    inventory = db.fetch_all(
        "SELECT kit_id,color,size,quantity FROM moroop.kits WHERE kit_id=%s ORDER BY color,size",
        (kit_id,),
    )
    if not inventory:
        return {"found": False, "kit_id": kit_id}
    references = db.fetch_all(
        "SELECT shift_id,state,outcome,count(*) AS job_count FROM moroop.jobs "
        "WHERE payload->>'kit_id'=%s GROUP BY shift_id,state,outcome ORDER BY shift_id,state,outcome",
        (kit_id,),
    )
    return {"found": True, "kit_id": kit_id, "inventory": inventory, "job_references": references}
