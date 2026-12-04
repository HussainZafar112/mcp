"""Typed response schemas advertised by the MCP tools."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class OutputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PageInfo(OutputModel):
    limit: int
    offset: int
    total: int
    has_more: bool


class JobRow(OutputModel):
    shift_id: str
    id: str
    created_at: datetime | None = None
    state: str | None = None
    outcome: str | None = None
    termination_reason: str | None = None
    release_date: datetime | None = None
    start_time: datetime | None = None
    due_date: datetime | None = None
    finish_time: datetime | None = None
    payload: dict[str, Any] | None = None


class OperationRow(OutputModel):
    shift_id: str
    id: str
    created_at: datetime | None = None
    job_id: str | None = None
    priority: int | None = None
    state: str | None = None
    outcome: str | None = None
    termination_reason: str | None = None
    retry_count: int | None = None
    start_time: datetime | None = None
    finish_time: datetime | None = None
    payload: dict[str, Any] | None = None
    dependencies: list[dict[str, Any]] | None = None


class DispatchEventRow(OutputModel):
    shift_id: str
    id: str
    created_at: datetime | None = None
    event_type: str | None = None
    operation_id: str | None = None
    changes: Any = None
    meta_data: dict[str, Any] | None = None


class RobotStateRow(OutputModel):
    shift_id: str
    id: int
    created_at: datetime | None = None
    operating_mode: str | None = None
    state: str | None = None
    stuck_reason: str | None = None
    pos_x: float | None = None
    pos_y: float | None = None
    pos_theta: float | None = None
    velocity_x: float | None = None
    velocity_y: float | None = None
    velocity_omega: float | None = None
    current_position_id: int | None = None
    navigating_to_position_id: int | None = None
    last_navigated_position_id: int | None = None
    next_goal_timestamp: datetime | None = None
    tl_charge_state: int | None = None
    tr_charge_state: int | None = None
    bl_charge_state: int | None = None
    br_charge_state: int | None = None
    is_robot_charging: bool | None = None
    tl_charging: bool | None = None
    tr_charging: bool | None = None
    bl_charging: bool | None = None
    br_charging: bool | None = None
    robot_uptime: float | None = None
    diagnostics: dict[str, Any] | None = None


class KitRow(OutputModel):
    kit_id: str
    color: str
    size: str
    quantity: int | None = None


class JobSearchResult(OutputModel):
    items: list[JobRow]
    page: PageInfo


class OperationSearchResult(OutputModel):
    items: list[OperationRow]
    page: PageInfo


class DispatchSearchResult(OutputModel):
    items: list[DispatchEventRow]
    page: PageInfo


class RobotSearchResult(OutputModel):
    items: list[RobotStateRow]
    page: PageInfo


class KitSearchResult(OutputModel):
    items: list[KitRow]
    page: PageInfo


class ShiftWindow(OutputModel):
    observed_start_utc: datetime | None = None
    observed_end_utc: datetime | None = None


class ShiftEntry(OutputModel):
    shift_id: str
    record_counts: dict[str, int]
    observed_window: ShiftWindow


class ShiftListResult(OutputModel):
    shifts: list[ShiftEntry]
    time_basis: str
    window_note: str


class CategoryCount(OutputModel):
    value: str | None
    count: int


class RecordCounts(OutputModel):
    jobs: int
    operations: int
    dispatch_events: int
    robot_state_cleaned: int


class ShiftSummary(OutputModel):
    found: bool
    shift_id: str
    record_counts: RecordCounts | None = None
    job_outcomes: list[CategoryCount] = Field(default_factory=list)
    job_states: list[CategoryCount] = Field(default_factory=list)
    operation_outcomes: list[CategoryCount] = Field(default_factory=list)
    operation_states: list[CategoryCount] = Field(default_factory=list)
    dispatch_event_types: list[CategoryCount] = Field(default_factory=list)
    robot_states: list[CategoryCount] = Field(default_factory=list)
    robot_stuck_reasons: list[CategoryCount] = Field(default_factory=list)
    telemetry_window_utc: ShiftWindow | None = None


class ShiftComparisonResult(OutputModel):
    shifts: list[ShiftSummary]


class JobEvidenceResult(OutputModel):
    found: bool
    shift_id: str
    job_id: str
    job: JobRow | None = None
    operations: list[OperationRow] = Field(default_factory=list)
    dispatch_events: list[DispatchEventRow] = Field(default_factory=list)
    event_limit: int | None = None
    events_truncated: bool = False


class KitJobReference(OutputModel):
    shift_id: str
    state: str | None = None
    outcome: str | None = None
    job_count: int


class KitReferencesResult(OutputModel):
    found: bool
    kit_id: str
    inventory: list[KitRow] = Field(default_factory=list)
    job_references: list[KitJobReference] = Field(default_factory=list)




class InvestigationEvidence(OutputModel):
    shift_id: str
    entity_type: str
    entity_id: str
    linked_at: datetime | None = None


class InvestigationEvent(OutputModel):
    event_type: str
    previous_status: str | None = None
    new_status: str
    note: str
    actor: str
    created_at: datetime | None = None


class InvestigationRow(OutputModel):
    id: int
    title: str
    summary: str
    priority: str
    status: str
    created_by: str
    created_at: datetime
    updated_at: datetime
    evidence: list[InvestigationEvidence] = Field(default_factory=list)
    events: list[InvestigationEvent] = Field(default_factory=list)


class InvestigationCreateResult(OutputModel):
    investigation: InvestigationRow
    evidence: list[InvestigationEvidence]
    events: list[InvestigationEvent]


class InvestigationUpdateResult(OutputModel):
    investigation: InvestigationRow
    event: InvestigationEvent


class InvestigationSearchResult(OutputModel):
    items: list[InvestigationRow]
    page: PageInfo
