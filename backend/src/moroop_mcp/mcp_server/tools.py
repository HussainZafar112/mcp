from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.resolve import Elicit, Resolve
from mcp.types import ToolAnnotations

from moroop_mcp.config import INVESTIGATION_ACTOR
from moroop_mcp.mcp_server.outputs import (
    DispatchSearchResult, InvestigationCreateResult, InvestigationSearchResult, InvestigationUpdateResult, JobEvidenceResult,
    JobSearchResult, KitReferencesResult, KitSearchResult, OperationSearchResult, RobotSearchResult,
    ShiftComparisonResult, ShiftListResult, ShiftSummary,
)
from moroop_mcp.mcp_server.server import AppContext, mcp
from moroop_mcp.services.operations import OperationsService


SHIFT_KEY_PATTERN = r"^\d{4}_\d{2}_\d{2}_(morning|evening)$"
KIT_ID_PATTERN = r"^K\d{3}$"
ShiftId = Annotated[
    str | None,
    Field(pattern=SHIFT_KEY_PATTERN, description="Exact shift key from the dataset, with underscores; for example 2026_07_27_evening. Do not pass a natural-language date or a key with spaces."),
]
ShiftKey = Annotated[str, Field(pattern=SHIFT_KEY_PATTERN, description="Exact shift key, such as 2026_07_27_evening.")]

# Every value each category column holds in the loaded MoRoOp data. Listing
# them in the schema shows the model the real spellings, and the server refuses
# an invented value with the allowed list instead of returning a silent zero.
LifecycleState = Literal["COMPLETED"]
TerminationReason = Literal["NONE", "TIMEOUT"]
JobType = Literal["kit supply", "empty_box_refill", "charging"]
OperationGoal = Literal["warehouse", "assembly", "kitting", "charging"]
DispatchEventType = Literal[
    "operation_added", "operation_start_requested", "operation_start_denied", "operation_started",
    "operation_completed", "operation_failed", "operation_dispatcher_started", "operation_dispatcher_paused",
    "operation_dispatcher_resumed", "operation_dispatcher_stopped",
]
RobotState = Literal["Navigating", "Idle", "Nonautonomous", "Initializing", "Paused", "Waiting"]
StuckReason = Literal["None", "ObstacleInTheWay", "GoalObstructed"]
KitColor = Literal["red", "blue", "yellow", "green"]
KitSize = Literal["small", "large"]
Limit = Annotated[
    int,
    Field(ge=1, le=100, description="Maximum number of matching records in this page (1–100). Check page.has_more and request the next offset when all matches are needed."),
]
Offset = Annotated[
    int,
    Field(ge=0, le=100000, description="Zero-based number of matching records to skip. Use 0 for the first page; increase by the previous page limit to continue."),
]
SortOrder = Literal["asc", "desc"]
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
WRITE_ACTION = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False)


class InvestigationApproval(BaseModel):
    approved: bool = Field(description="Approve only after reviewing the complete investigation content, evidence links, and configured actor.")


class EvidenceReference(BaseModel):
    shift_id: str = Field(min_length=1, max_length=100, description="Exact shift key for the source record, returned by list_shifts or the record search tool.")
    entity_type: Literal["job", "operation", "dispatch_event", "robot_state_cleaned", "robot_state_raw"] = Field(description="Which existing source table contains the record: job, operation, dispatch event, or robot-state sample.")
    entity_id: str = Field(min_length=1, max_length=100, description="Exact source record ID within that shift. This stores a reference to the source row; it does not edit that row. Telemetry IDs are decimal integers.")


def _open_investigation_approval(
    ctx: Context[AppContext], title: str, summary: str,
    priority: Literal["low", "normal", "high", "critical"], evidence: list[EvidenceReference],
) -> Elicit[InvestigationApproval]:
    title, summary = title.strip(), summary.strip()
    canonical_evidence = [
        {"shift_id": item.shift_id.strip(), "entity_type": item.entity_type, "entity_id": item.entity_id.strip()}
        for item in evidence
    ]
    if not INVESTIGATION_ACTOR.strip():
        raise ToolError("The configured investigation actor label must not be blank")
    _service(ctx).validate_investigation_evidence(canonical_evidence, title=title)
    details = {"title": title, "summary": summary, "priority": priority,
               "evidence": canonical_evidence, "actor": INVESTIGATION_ACTOR}
    import json
    details_text = json.dumps(details, sort_keys=True, separators=(",", ":"))
    return Elicit(
        message="\n".join([
            "Approve opening this operational investigation? It only tracks the issue and never controls a robot.",
            f"Title: {title}",
            f"Summary: {summary}",
            f"Priority: {priority}",
            "Evidence: " + "; ".join(f"{e['entity_type']} {e['entity_id']} in {e['shift_id']}" for e in canonical_evidence),
            f"Saved as (configured by the server, not authenticated): {INVESTIGATION_ACTOR}",
            f"Approval details: {details_text}",
        ]),
        schema=InvestigationApproval,
    )


def _update_investigation_approval(
    ctx: Context[AppContext], investigation_id: int, expected_title: str,
    expected_status: Literal["open", "investigating", "resolved", "dismissed"],
    status: Literal["open", "investigating", "resolved", "dismissed"], note: str,
) -> Elicit[InvestigationApproval]:
    service = _service(ctx)
    current = service.get_investigation(investigation_id)
    if current["title"] != expected_title:
        raise ToolError("Investigation title does not match this ID; search it again and retry")
    if current["status"] != expected_status:
        raise ToolError("Investigation status has changed; search it again and retry with the current status")
    note = note.strip()
    if len(note) < 3:
        raise ToolError("Status change reason must contain at least 3 non-whitespace characters")
    if status == current["status"]:
        raise ToolError(f"Investigation {investigation_id} is already {status}")
    details = {"investigation_id": investigation_id, "expected_title": expected_title,
               "current_status": expected_status, "requested_status": status,
               "reason": note, "actor": INVESTIGATION_ACTOR}
    import json
    details_text = json.dumps(details, sort_keys=True, separators=(",", ":"))
    return Elicit(
        message="\n".join([
            "Approve this investigation status change?",
            f"Investigation {investigation_id}: {expected_title}",
            f"Status: {expected_status} -> {status}",
            f"Reason: {note}",
            f"Saved as (configured by the server, not authenticated): {INVESTIGATION_ACTOR}",
            f"Approval details: {details_text}",
        ]),
        schema=InvestigationApproval,
    )


def _service(ctx: Context[AppContext]) -> OperationsService:
    return OperationsService(ctx.request_context.lifespan_context.database)


@mcp.tool(name="search_jobs", title="Search jobs", annotations=READ_ONLY)
def search_jobs(
    ctx: Context[AppContext],
    shift_id: ShiftId = None,
    job_id: Annotated[str | None, Field(description="Exact job ID. Add shift_id when known; if omitted, search for that ID across shifts. Results include the shift key needed for linked-record lookups.")] = None,
    state: Annotated[LifecycleState | None, Field(description="Lifecycle state, not the outcome. Every job in this dataset is COMPLETED, including failed ones; to find failures use outcome.")] = None,
    outcome: Annotated[
        Literal["SUCCESS", "FAILURE"] | None,
        Field(description="Job result only: exact uppercase SUCCESS or FAILURE. This differs from lifecycle state; failed jobs can have state COMPLETED."),
    ] = None,
    job_type: Annotated[JobType | None, Field(description="job_type stored in the job payload.")] = None,
    kit_id: Annotated[str | None, Field(pattern=KIT_ID_PATTERN, description="Exact kit_id from the job payload, K001 to K030 (uppercase K and three digits). Use this to find jobs that reference a kit.")] = None,
    released_from: Annotated[datetime | None, Field(description="Inclusive lower bound for release_date. Supply ISO-8601 with a UTC offset, such as 2026-07-27T20:00:00+05:00.")] = None,
    released_to: Annotated[datetime | None, Field(description="Inclusive upper bound for release_date. Supply ISO-8601 with a UTC offset; must not be earlier than released_from.")] = None,
    due_from: Annotated[datetime | None, Field(description="Inclusive lower bound for due_date. Supply ISO-8601 with a UTC offset.")] = None,
    due_to: Annotated[datetime | None, Field(description="Inclusive upper bound for due_date; must not precede due_from.")] = None,
    termination_reason: Annotated[TerminationReason | None, Field(description="Stored job termination_reason. Every job in this dataset has NONE; it does not record dispatcher refusals.")] = None,
    late: Annotated[bool | None, Field(description="Filter by finish_time > due_date. Late is independent of SUCCESS/FAILURE; missing due or finish times are excluded from both values.")] = None,
    sort_by: Annotated[Literal["created_at", "release_date", "due_date", "start_time", "finish_time", "state", "outcome"], Field(description="Deterministic primary sort key. Ties use shift_id and id.")] = "created_at",
    sort_order: Annotated[SortOrder, Field(description="Sort ascending or descending; null sort values are last.")] = "asc",
    limit: Limit = 25,
    offset: Offset = 0,
) -> JobSearchResult:
    """Filter and page jobs by exact ID, shift, state/outcome, payload fields, release/due windows, lateness, termination reason, and a documented sort order. SUCCESS/FAILURE is the recorded outcome, not lifecycle state. Late means finish_time > due_date when both exist; it does not alter the recorded outcome. All output timestamps are UTC. A kit_id in payload is only a reference; it does not prove physical consumption or identify a color/size variant. Check page.has_more when retrieving all matches."""
    return _service(ctx).search_jobs(
        shift_id=shift_id, job_id=job_id, state=state, outcome=outcome, job_type=job_type, kit_id=kit_id,
        released_from=released_from, released_to=released_to, due_from=due_from, due_to=due_to,
        termination_reason=termination_reason, late=late, sort_by=sort_by, sort_order=sort_order,
        limit=limit, offset=offset,
    )


@mcp.tool(name="search_operations", title="Search operations", annotations=READ_ONLY)
def search_operations(
    ctx: Context[AppContext],
    shift_id: ShiftId = None,
    job_id: Annotated[str | None, Field(description="Exact parent job ID. Pair with shift_id; IDs are scoped by shift.")] = None,
    state: Annotated[LifecycleState | None, Field(description="Lifecycle state, not the outcome. Every operation in this dataset is COMPLETED, including failed ones; there is no denied or refused state.")] = None,
    outcome: Annotated[
        Literal["SUCCESS", "FAILURE"] | None,
        Field(description="Operation result only: exact uppercase SUCCESS or FAILURE. This differs from state."),
    ] = None,
    min_priority: Annotated[int | None, Field(ge=0, description="Keep operations whose priority is at least this value.")] = None,
    min_retry_count: Annotated[int | None, Field(ge=0, description="Keep operations whose retry_count is at least this value.")] = None,
    goal: Annotated[OperationGoal | None, Field(description="Goal in payload.goal, lowercase. This does not map goals to telemetry position IDs.")] = None,
    created_from: Annotated[datetime | None, Field(description="Inclusive lower bound on operation created_at; supply an ISO-8601 timestamp with offset.")] = None,
    created_to: Annotated[datetime | None, Field(description="Inclusive upper bound on operation created_at.")] = None,
    started_from: Annotated[datetime | None, Field(description="Inclusive lower bound on operation start_time.")] = None,
    started_to: Annotated[datetime | None, Field(description="Inclusive upper bound on operation start_time.")] = None,
    finished_from: Annotated[datetime | None, Field(description="Inclusive lower bound on operation finish_time.")] = None,
    finished_to: Annotated[datetime | None, Field(description="Inclusive upper bound on operation finish_time.")] = None,
    termination_reason: Annotated[TerminationReason | None, Field(description="Stored operation termination_reason: NONE, or TIMEOUT for operations that timed out. It does not record dispatcher refusals.")] = None,
    sort_by: Annotated[Literal["created_at", "start_time", "finish_time", "priority", "retry_count"], Field(description="Deterministic sort key. Ties use shift_id and id.")] = "created_at",
    sort_order: Annotated[SortOrder, Field(description="Sort ascending or descending; null sort values are last.")] = "asc",
    limit: Limit = 25,
    offset: Offset = 0,
) -> OperationSearchResult:
    """Filter and page operations by their parent job, exact goal, state/outcome, priority/retries, termination reason, and created/start/finish time windows. Date filters require offsets; all returned timestamps are UTC. Outcome and state are independent source fields. Sort defaults to created_at ascending with shift_id/id tie-breakers. Goal names have no authoritative mapping to telemetry position IDs. Use get_job_evidence for a job with linked operations and events. Dispatcher start refusals/denials are not operation fields: they are dispatch events, found with search_dispatch_events(event_type='operation_start_denied')."""
    return _service(ctx).search_operations(
        shift_id=shift_id, job_id=job_id, state=state, outcome=outcome,
        min_priority=min_priority, min_retry_count=min_retry_count, goal=goal,
        created_from=created_from, created_to=created_to, started_from=started_from, started_to=started_to,
        finished_from=finished_from, finished_to=finished_to, termination_reason=termination_reason,
        sort_by=sort_by, sort_order=sort_order, limit=limit, offset=offset,
    )


@mcp.tool(name="get_job_evidence", title="Get job evidence", annotations=READ_ONLY)
def get_job_evidence(
    ctx: Context[AppContext],
    shift_id: Annotated[str, Field(pattern=SHIFT_KEY_PATTERN, description="Exact shift key for the job, such as 2026_07_27_evening. Required because job_id alone is not a globally unique key.")],
    job_id: Annotated[str, Field(min_length=1, max_length=100, description="Exact job ID, paired with shift_id.")],
    event_limit: Annotated[int, Field(ge=1, le=500, description="Maximum number of linked dispatcher events to include (1–500). Check events_truncated before claiming the full event history.")] = 100,
) -> JobEvidenceResult:
    """Fetch a job by composite (shift_id, job_id), its child operations in chronological start/created order, and dispatcher events linked by (shift_id, operation_id). Returns found=false for a missing job. Timestamps are UTC; check events_truncated before describing complete history. Job/operation state, outcome, and termination_reason are independent source fields; do not derive one from another."""
    return _service(ctx).get_job_evidence(shift_id, job_id, event_limit)


@mcp.tool(name="search_dispatch_events", title="Search dispatcher events", annotations=READ_ONLY)
def search_dispatch_events(
    ctx: Context[AppContext],
    shift_id: ShiftId = None,
    operation_id: Annotated[str | None, Field(description="Exact operation ID; pair with shift_id to scope it correctly.")] = None,
    event_type: Annotated[DispatchEventType | None, Field(description="Dispatcher event_type, not a robot state or stuck_reason. operation_start_denied is the dispatcher refusing to start an operation. For robot obstacle telemetry, use search_robot_states with stuck_reason='ObstacleInTheWay'.")] = None,
    from_time: Annotated[datetime | None, Field(description="Inclusive lower bound on event created_at. Use ISO-8601 with a UTC offset, such as 2026-07-27T20:00:00+05:00.")] = None,
    to_time: Annotated[datetime | None, Field(description="Inclusive upper bound on event created_at. Use ISO-8601 with a UTC offset; must not be earlier than from_time.")] = None,
    limit: Limit = 25,
    offset: Offset = 0,
) -> DispatchSearchResult:
    """Search events by exact shift, operation, type, and inclusive UTC-aware time bounds. Results sort chronologically by created_at ascending by default, then shift/id; page totals and has_more expose incomplete results. Metadata may be missing or incomplete and is not a guaranteed causal explanation. Obstacle telemetry is in search_robot_states."""
    return _service(ctx).search_dispatch_events(
        shift_id=shift_id, operation_id=operation_id, event_type=event_type,
        from_time=from_time, to_time=to_time, limit=limit, offset=offset,
    )


@mcp.tool(name="search_robot_states", title="Search robot telemetry", annotations=READ_ONLY)
def search_robot_states(
    ctx: Context[AppContext],
    source: Annotated[Literal["cleaned", "raw"], Field(description="Use cleaned by default for normalized, analysis-ready telemetry. Choose raw only when the user explicitly asks to inspect source/raw observations.")] = "cleaned",
    shift_id: ShiftId = None,
    state: Annotated[RobotState | None, Field(description="Robot lifecycle value. This is not an issue/reason category; obstacles are in stuck_reason.")] = None,
    stuck_reason: Annotated[StuckReason | None, Field(description="Why the robot was stuck. ObstacleInTheWay: something blocked its path. GoalObstructed: its destination was blocked. The string 'None' means no recorded stuck reason.")] = None,
    position_id: Annotated[int | None, Field(description="Exact current_position_id to match.")] = None,
    navigating_to_position_id: Annotated[int | None, Field(description="Exact target position ID in navigating_to_position_id.")] = None,
    is_robot_charging: Annotated[bool | None, Field(description="Filter charging status; pass true or false, not a string.")] = None,
    battery_sensor: Annotated[Literal["tl", "tr", "bl", "br"] | None, Field(description="Sensor field: top-left (tl), top-right (tr), bottom-left (bl), bottom-right (br). These labels do not establish front/rear orientation. Required when charge_below is set.")] = None,
    charge_below: Annotated[int | None, Field(ge=0, le=100, description="Return records where the selected battery sensor charge is below this percentage (0–100). Must be paired with battery_sensor.")] = None,
    from_time: Annotated[datetime | None, Field(description="Inclusive lower bound on telemetry created_at. Use ISO-8601 with a UTC offset.")] = None,
    to_time: Annotated[datetime | None, Field(description="Inclusive upper bound on telemetry created_at. Use ISO-8601 with a UTC offset; must not be earlier than from_time.")] = None,
    include_diagnostics: Annotated[bool, Field(description="Include raw diagnostics JSON only if needed for debugging; omit for ordinary questions to keep results concise.")] = False,
    sort_by: Annotated[Literal["created_at", "tl_charge_state", "tr_charge_state", "bl_charge_state", "br_charge_state", "robot_uptime", "current_position_id"], Field(description="Sort by a supported time, battery, uptime, or position field. Use a battery field with ascending order and limit=1 to get the minimum; descending gives the maximum.")] = "created_at",
    sort_order: Annotated[SortOrder, Field(description="Sort ascending or descending; null values are last and ties use shift_id/id.")] = "asc",
    limit: Limit = 25,
    offset: Offset = 0,
) -> RobotSearchResult:
    """Search paged telemetry by shift/time, lifecycle state, stuck reason, positions, charging, or battery threshold. For obstacle reports use exact case-sensitive stuck_reason='ObstacleInTheWay'; state is not an incident category. Timestamp outputs are UTC. Results sort by created_at ascending by default; choose a battery field ascending/limit=1 for minimum or descending/limit=1 for maximum. tl/tr/bl/br are sensor positions only; front/rear orientation is undocumented. There is no robot_id or authoritative goal-to-position map, so samples cannot identify a robot or prove a named goal maps to a numeric position. Use cleaned data by default; check page.has_more and total."""
    return _service(ctx).search_robot_states(
        source=source, shift_id=shift_id, state=state, stuck_reason=stuck_reason,
        position_id=position_id, navigating_to_position_id=navigating_to_position_id,
        is_robot_charging=is_robot_charging, battery_sensor=battery_sensor, charge_below=charge_below,
        from_time=from_time, to_time=to_time, include_diagnostics=include_diagnostics,
        limit=limit, offset=offset, sort_by=sort_by, sort_order=sort_order,
    )


@mcp.tool(name="list_shifts", title="List available shifts", annotations=READ_ONLY)
def list_shifts(ctx: Context[AppContext]) -> ShiftListResult:
    """List exact shift IDs present in operational tables, with per-table record counts and earliest/latest created_at timestamps in UTC. These are observed record bounds, not scheduled shift boundaries; missing IDs mean no records were found under that shift ID."""
    return _service(ctx).list_shifts()


@mcp.tool(name="get_shift_summary", title="Get shift summary", annotations=READ_ONLY)
def get_shift_summary(
    ctx: Context[AppContext],
    shift_id: Annotated[str, Field(pattern=SHIFT_KEY_PATTERN, description="Exact shift key, such as 2026_07_27_evening. Required; do not pass a natural-language shift description.")],
) -> ShiftSummary:
    """Return grouped record totals and recorded categories for one exact shift ID, plus cleaned telemetry's observed UTC time window. Counts do not include individual records. This does not define scheduled shift boundaries or derive job outcomes from child operations. Use list_shifts to discover valid IDs; a missing ID returns found=false."""
    return _service(ctx).get_shift_summary(shift_id)


@mcp.tool(name="search_kits", title="Search kit inventory", annotations=READ_ONLY)
def search_kits(
    ctx: Context[AppContext],
    kit_id: Annotated[str | None, Field(pattern=KIT_ID_PATTERN, description="Exact kit key, K001 to K030. Use when looking up a known kit.")] = None,
    color: Annotated[KitColor | None, Field(description="Kit color, lowercase.")] = None,
    size: Annotated[KitSize | None, Field(description="Kit size, lowercase.")] = None,
    min_quantity: Annotated[int | None, Field(ge=0, description="Only include inventory variants with quantity greater than or equal to this value.")] = None,
    limit: Limit = 25,
    offset: Offset = 0,
) -> KitSearchResult:
    """Search inventory rows by exact kit ID, color, size, or a minimum quantity. Quantity has no recorded effective timestamp and is an undated snapshot. Use get_kit_job_references to count job payloads carrying a kit_id; that link does not prove physical consumption or a variant."""
    return _service(ctx).search_kits(
        kit_id=kit_id, color=color, size=size, min_quantity=min_quantity, limit=limit, offset=offset,
    )


@mcp.tool(name="get_kit_job_references", title="Get kit job references", annotations=READ_ONLY)
def get_kit_job_references(
    ctx: Context[AppContext],
    kit_id: Annotated[str, Field(pattern=KIT_ID_PATTERN, description="Exact kit key appearing in the inventory and job payloads, K001 to K030.")],
) -> KitReferencesResult:
    """Look up inventory rows for an exact kit ID and count job records whose payload.kit_id references it. This is a data-key relationship only; it does not prove inventory consumption or identify which color/size variant a job used. Inventory has no effective timestamp, so quantities are undated snapshots."""
    return _service(ctx).get_kit_references(kit_id)


@mcp.tool(name="compare_shifts", title="Compare shifts", annotations=READ_ONLY)
def compare_shifts(
    ctx: Context[AppContext],
    shift_ids: Annotated[list[ShiftKey], Field(min_length=2, max_length=5, description="Two to five distinct exact shift keys, e.g. ['2026_07_27_morning','2026_07_27_evening']. Natural-language names and duplicate keys are invalid.")],
) -> ShiftComparisonResult:
    """Compare grouped summaries for two to five exact, distinct shift IDs. Includes counts and categories, not individual records. Use list_shifts to discover IDs; missing IDs are returned with found=false. No scheduled boundaries are inferred."""
    return _service(ctx).compare_shifts(shift_ids)


@mcp.tool(name="open_investigation", title="Open an operational investigation (asks for approval)", annotations=WRITE_ACTION, meta={"anthropic/requiresUserInteraction": True})
async def open_investigation(
    ctx: Context[AppContext],
    title: Annotated[str, Field(min_length=5, max_length=200, description="Short, specific investigation title shown in the approval prompt and search results.")],
    summary: Annotated[str, Field(min_length=10, max_length=2000, description="Why this investigation is being opened and the observed concern; preserve uncertainty and do not claim unverified causes.")],
    priority: Annotated[Literal["low", "normal", "high", "critical"], Field(description="Requested investigation priority. This records triage; it does not dispatch or control a robot.")],
    evidence: Annotated[list[EvidenceReference], Field(min_length=1, max_length=20, description="One to twenty exact evidence links. Every referenced record must exist in its supplied shift.")],
    approval: Annotated[InvestigationApproval, Resolve(_open_investigation_approval)],
) -> InvestigationCreateResult:
    """Create a project-tracking investigation, never a robot command. Before saving, the client must show the full title, summary, priority, source record references, and configured actor and receive explicit approval. Each evidence item links to an existing row by shift_id + entity_type + entity_id; it records a reference and does not edit that operational row. The investigation, its evidence references, and its opening audit event are saved in one database transaction: all are committed together, or all are rolled back. Actor is a server-configured label, not a verified identity. A new investigation is refused while an active (open or investigating) one has the same title or exactly the same evidence links; check search_investigations(status=...) and update the existing one instead."""
    service = _service(ctx)
    title, summary = title.strip(), summary.strip()
    if len(title) < 5:
        raise ToolError("Investigation title must contain at least 5 non-whitespace characters")
    if len(summary) < 10:
        raise ToolError("Investigation summary must contain at least 10 non-whitespace characters")
    canonical_evidence = [{"shift_id": item.shift_id.strip(), "entity_type": item.entity_type, "entity_id": item.entity_id.strip()} for item in evidence]
    if not approval.approved:
        raise ToolError("Investigation was not opened: approval was declined or cancelled.")
    try:
        return service.open_investigation(
            title=title, summary=summary, priority=priority,
            evidence=canonical_evidence, created_by=INVESTIGATION_ACTOR,
        )
    except ToolError:
        raise
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool(name="update_investigation", title="Update investigation status (asks for approval)", annotations=WRITE_ACTION, meta={"anthropic/requiresUserInteraction": True})
async def update_investigation(
    ctx: Context[AppContext],
    investigation_id: Annotated[int, Field(ge=1, description="Exact investigation ID returned by open_investigation or search_investigations.")],
    expected_title: Annotated[str, Field(min_length=5, max_length=200, description="Current title, read with search_investigations(investigation_id=...). The update is refused if it no longer matches the ID.")],
    expected_status: Annotated[Literal["open", "investigating", "resolved", "dismissed"], Field(description="Current status from search_investigations. The update is refused if the record has since changed.")],
    status: Annotated[Literal["open", "investigating", "resolved", "dismissed"], Field(description="Requested new status. The current status is shown for confirmation; no-op updates are refused.")],
    note: Annotated[str, Field(min_length=3, max_length=2000, description="Required reason for the status change. It is shown in the client approval prompt and saved in the audit event.")],
    approval: Annotated[InvestigationApproval, Resolve(_update_investigation_approval)],
) -> InvestigationUpdateResult:
    """Change an investigation's project-tracking status, never robot operations. The client must show the investigation ID, exact title, current and requested statuses, required reason, and configured actor and receive explicit approval. The server rejects missing, stale, or no-op changes. The new status and its audit event are saved in one database transaction: both are committed together, or neither is saved. Claude Code shows approval in its interactive terminal; the website host shows its confirmation in the manual tool-call form."""
    service = _service(ctx)
    if not approval.approved:
        raise ToolError("Investigation was not updated: approval was declined or cancelled.")
    note = note.strip()
    return service.update_investigation(
        investigation_id=investigation_id, expected_title=expected_title,
        expected_status=expected_status,
        status=status, note=note, actor=INVESTIGATION_ACTOR,
    )


@mcp.tool(name="search_investigations", title="Search operational investigations", annotations=READ_ONLY)
def search_investigations(
    ctx: Context[AppContext],
    investigation_id: Annotated[int | None, Field(ge=1, description="Exact investigation ID. Use this to read an investigation's current title and status before calling update_investigation.")] = None,
    status: Annotated[Literal["open", "investigating", "resolved", "dismissed"] | None, Field(description="Filter by current status. 'Active' investigations are open or investigating.")] = None,
    priority: Annotated[Literal["low", "normal", "high", "critical"] | None, Field(description="Filter by triage priority.")] = None,
    shift_id: ShiftId = None,
    limit: Limit = 25,
    offset: Offset = 0,
) -> InvestigationSearchResult:
    """Read-only, paged search of investigations by exact ID, current status, priority, or a shift referenced in their evidence; filters combine. Returns each investigation with its linked source-record references and status-event history, newest activity first. Use update_investigation to change a status; this search never changes data."""
    return _service(ctx).search_investigations(
        investigation_id=investigation_id, status=status, priority=priority,
        shift_id=shift_id, limit=limit, offset=offset,
    )


def reject_unknown_arguments(server: MCPServer) -> None:
    """Refuse arguments a tool does not declare instead of silently dropping them.

    By default the SDK ignores unknown keys, so a misspelled filter such as
    search_jobs(shift="...") ran with no shift filter and returned all shifts.
    The SDK validates calls against fn_metadata.arg_model at call time, so a
    stricter subclass takes effect for every call; the published schema says
    the same to clients with additionalProperties=false.
    """
    for tool in server._tool_manager.list_tools():
        arg_model = tool.fn_metadata.arg_model
        if arg_model.model_config.get("extra") == "forbid":
            continue
        tool.fn_metadata.arg_model = type(arg_model.__name__, (arg_model,), {
            "__module__": arg_model.__module__,
            "model_config": ConfigDict(**arg_model.model_config, extra="forbid"),
        })
        tool.parameters["additionalProperties"] = False


reject_unknown_arguments(mcp)
