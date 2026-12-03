from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import Field

from mcp.server.mcpserver import Context
from mcp.types import ToolAnnotations

from moroop_mcp.mcp_server.server import AppContext, mcp
from moroop_mcp.services.operations import OperationsService


ShiftId = Annotated[str | None, Field(description="Exact shift key, for example 2026_07_27_evening")]
Limit = Annotated[int, Field(ge=1, le=100, description="Page size; maximum 100")]
Offset = Annotated[int, Field(ge=0, le=100000, description="Number of matching records to skip")]
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


def _service(ctx: Context[AppContext]) -> OperationsService:
    return OperationsService(ctx.request_context.lifespan_context.database)


@mcp.tool(name="search_jobs", annotations=READ_ONLY)
def search_jobs(
    ctx: Context[AppContext],
    shift_id: ShiftId = None,
    state: str | None = None,
    outcome: str | None = None,
    job_type: str | None = None,
    kit_id: str | None = None,
    released_from: datetime | None = None,
    released_to: datetime | None = None,
    limit: Limit = 25,
    offset: Offset = 0,
) -> dict[str, Any]:
    """Search paged job records. Filters include lifecycle fields and the observed kit_id/job_type in the JSON payload."""
    return _service(ctx).search_jobs(
        shift_id=shift_id, state=state, outcome=outcome, job_type=job_type, kit_id=kit_id,
        released_from=released_from, released_to=released_to, limit=limit, offset=offset,
    )


@mcp.tool(name="search_operations", annotations=READ_ONLY)
def search_operations(
    ctx: Context[AppContext],
    shift_id: ShiftId = None,
    job_id: str | None = None,
    state: str | None = None,
    outcome: str | None = None,
    min_priority: Annotated[int | None, Field(ge=0)] = None,
    min_retry_count: Annotated[int | None, Field(ge=0)] = None,
    limit: Limit = 25,
    offset: Offset = 0,
) -> dict[str, Any]:
    """Search operations linked to jobs by shift_id and job_id, with state, outcome, priority, and retry filters."""
    return _service(ctx).search_operations(
        shift_id=shift_id, job_id=job_id, state=state, outcome=outcome,
        min_priority=min_priority, min_retry_count=min_retry_count, limit=limit, offset=offset,
    )


@mcp.tool(name="get_job_evidence", annotations=READ_ONLY)
def get_job_evidence(
    ctx: Context[AppContext],
    shift_id: Annotated[str, Field(description="Exact shift key, for example 2026_07_27_evening")],
    job_id: Annotated[str, Field(min_length=1, max_length=100)],
    event_limit: Annotated[int, Field(ge=1, le=500)] = 100,
) -> dict[str, Any]:
    """Fetch one job plus its child operations and dispatch events linked through those operations in the same shift."""
    return _service(ctx).get_job_evidence(shift_id, job_id, event_limit)


@mcp.tool(name="search_dispatch_events", annotations=READ_ONLY)
def search_dispatch_events(
    ctx: Context[AppContext],
    shift_id: ShiftId = None,
    operation_id: str | None = None,
    event_type: str | None = None,
    from_time: datetime | None = None,
    to_time: datetime | None = None,
    limit: Limit = 25,
    offset: Offset = 0,
) -> dict[str, Any]:
    """Search dispatcher events by shift, operation, event type, and inclusive ISO-8601 time range."""
    return _service(ctx).search_dispatch_events(
        shift_id=shift_id, operation_id=operation_id, event_type=event_type,
        from_time=from_time, to_time=to_time, limit=limit, offset=offset,
    )


@mcp.tool(name="search_robot_states", annotations=READ_ONLY)
def search_robot_states(
    ctx: Context[AppContext],
    source: Literal["cleaned", "raw"] = "cleaned",
    shift_id: ShiftId = None,
    state: str | None = None,
    stuck_reason: str | None = None,
    position_id: int | None = None,
    navigating_to_position_id: int | None = None,
    is_robot_charging: bool | None = None,
    battery_sensor: Literal["tl", "tr", "bl", "br"] | None = None,
    charge_below: Annotated[int | None, Field(ge=0, le=100)] = None,
    from_time: datetime | None = None,
    to_time: datetime | None = None,
    include_diagnostics: bool = False,
    limit: Annotated[int, Field(ge=1, le=100)] = 25,
    offset: Offset = 0,
) -> dict[str, Any]:
    """Search cleaned robot telemetry (default) or raw observations by state, position, charge, and time."""
    return _service(ctx).search_robot_states(
        source=source, shift_id=shift_id, state=state, stuck_reason=stuck_reason,
        position_id=position_id, navigating_to_position_id=navigating_to_position_id,
        is_robot_charging=is_robot_charging, battery_sensor=battery_sensor, charge_below=charge_below,
        from_time=from_time, to_time=to_time, include_diagnostics=include_diagnostics,
        limit=limit, offset=offset,
    )


@mcp.tool(name="get_shift_summary", annotations=READ_ONLY)
def get_shift_summary(
    ctx: Context[AppContext],
    shift_id: Annotated[str, Field(description="Exact shift key, for example 2026_07_27_evening")],
) -> dict[str, Any]:
    """Return grouped job, operation, dispatch-event, and cleaned robot-state counts for one shift."""
    return _service(ctx).get_shift_summary(shift_id)
