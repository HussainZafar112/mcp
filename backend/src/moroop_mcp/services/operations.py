from __future__ import annotations

from datetime import datetime
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from moroop_mcp.db.pool import PostgresDatabase
from moroop_mcp.repositories import operations as repository
from moroop_mcp.repositories import investigations as investigation_repository


def _require_timezone(value: datetime | None, name: str) -> None:
    if value is not None and value.utcoffset() is None:
        raise ToolError(f"{name} must include a UTC offset, such as Z or +00:00")


class OperationsService:
    """Validates domain constraints and delegates fixed queries to repositories."""

    def __init__(self, db: PostgresDatabase) -> None:
        self.db = db

    def search_jobs(self, **filters: Any) -> dict[str, Any]:
        for prefix in ("released", "due"):
            lower, upper = filters.get(f"{prefix}_from"), filters.get(f"{prefix}_to")
            _require_timezone(lower, f"{prefix}_from")
            _require_timezone(upper, f"{prefix}_to")
            if lower and upper and lower > upper:
                raise ToolError(f"{prefix}_from must be earlier than or equal to {prefix}_to")
        return repository.search_jobs(self.db, **filters)

    def search_operations(self, **filters: Any) -> dict[str, Any]:
        for prefix in ("created", "started", "finished"):
            lower, upper = filters.get(f"{prefix}_from"), filters.get(f"{prefix}_to")
            _require_timezone(lower, f"{prefix}_from")
            _require_timezone(upper, f"{prefix}_to")
            if lower and upper and lower > upper:
                raise ToolError(f"{prefix}_from must be earlier than or equal to {prefix}_to")
        return repository.search_operations(self.db, **filters)

    def get_job_evidence(self, shift_id: str, job_id: str, event_limit: int) -> dict[str, Any]:
        return repository.get_job_evidence(self.db, shift_id, job_id, event_limit)

    def search_dispatch_events(self, **filters: Any) -> dict[str, Any]:
        _require_timezone(filters.get("from_time"), "from_time")
        _require_timezone(filters.get("to_time"), "to_time")
        if filters.get("from_time") and filters.get("to_time") and filters["from_time"] > filters["to_time"]:
            raise ToolError("from_time must be earlier than or equal to to_time")
        return repository.search_dispatch_events(self.db, **filters)

    def search_robot_states(self, **filters: Any) -> dict[str, Any]:
        _require_timezone(filters.get("from_time"), "from_time")
        _require_timezone(filters.get("to_time"), "to_time")
        if filters.get("from_time") and filters.get("to_time") and filters["from_time"] > filters["to_time"]:
            raise ToolError("from_time must be earlier than or equal to to_time")
        if filters.get("charge_below") is not None and filters.get("battery_sensor") is None:
            raise ToolError("battery_sensor is required when charge_below is provided")
        return repository.search_robot_states(self.db, **filters)

    def get_shift_summary(self, shift_id: str) -> dict[str, Any]:
        return repository.get_shift_summary(self.db, shift_id)

    def list_shifts(self) -> dict[str, Any]:
        return repository.list_shifts(self.db)

    def list_shifts(self) -> dict[str, Any]:
        return repository.list_shifts(self.db)

    def compare_shifts(self, shift_ids: list[str]) -> dict[str, Any]:
        if not 2 <= len(shift_ids) <= 5:
            raise ToolError("Provide between 2 and 5 shift IDs")
        if len(set(shift_ids)) != len(shift_ids):
            raise ToolError("Shift IDs must be unique")
        return {"shifts": [repository.get_shift_summary(self.db, shift_id) for shift_id in shift_ids]}

    def search_kits(self, **filters: Any) -> dict[str, Any]:
        return repository.search_kits(self.db, **filters)

    def get_kit_references(self, kit_id: str) -> dict[str, Any]:
        return repository.get_kit_references(self.db, kit_id)

    def open_investigation(self, **record: Any) -> dict[str, Any]:
        record["title"] = record["title"].strip()
        record["summary"] = record["summary"].strip()
        if len(record["title"]) < 5:
            raise ToolError("Investigation title must contain at least 5 non-whitespace characters")
        if len(record["summary"]) < 10:
            raise ToolError("Investigation summary must contain at least 10 non-whitespace characters")
        evidence = record["evidence"]
        if not 1 <= len(evidence) <= 20:
            raise ToolError("Provide between 1 and 20 evidence records")
        keys = [(item["shift_id"], item["entity_type"], item["entity_id"]) for item in evidence]
        if len(keys) != len(set(keys)):
            raise ToolError("Evidence references must be unique")
        try:
            return investigation_repository.open_investigation(self.db, **record)
        except ValueError as exc:
            raise ToolError(str(exc)) from exc

    def validate_investigation_evidence(self, evidence: list[dict[str, str]], title: str | None = None) -> None:
        """Checks run before the approval prompt, so a person is never asked to approve a doomed write."""
        if not 1 <= len(evidence) <= 20:
            raise ToolError("Provide between 1 and 20 evidence records")
        keys = [(item["shift_id"], item["entity_type"], item["entity_id"]) for item in evidence]
        if len(keys) != len(set(keys)):
            raise ToolError("Evidence references must be unique")
        try:
            investigation_repository.validate_evidence(self.db, evidence)
            if title is not None:
                investigation_repository.find_active_duplicate(self.db, title, evidence)
        except ValueError as exc:
            raise ToolError(str(exc)) from exc

    def get_investigation(self, investigation_id: int) -> dict[str, Any]:
        result = investigation_repository.get_investigation(self.db, investigation_id)
        if result is None:
            raise ToolError(f"Investigation {investigation_id} was not found")
        return result

    def update_investigation(
        self, *, investigation_id: int, expected_title: str, expected_status: str, status: str,
        note: str, actor: str,
    ) -> dict[str, Any]:
        note = note.strip()
        if len(note) < 3:
            raise ToolError("Status change reason must contain at least 3 non-whitespace characters")
        if status == expected_status:
            raise ToolError(f"Investigation {investigation_id} is already {status}")
        try:
            return investigation_repository.update_investigation(
                self.db, investigation_id=investigation_id,
                expected_title=expected_title, expected_status=expected_status,
                status=status, note=note, actor=actor,
            )
        except ValueError as exc:
            raise ToolError(str(exc)) from exc

    def search_investigations(self, **filters: Any) -> dict[str, Any]:
        return investigation_repository.search_investigations(self.db, **filters)
