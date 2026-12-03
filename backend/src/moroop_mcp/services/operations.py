from __future__ import annotations

from datetime import datetime
from typing import Any

from moroop_mcp.db.pool import PostgresDatabase
from moroop_mcp.repositories import operations as repository


def _require_timezone(value: datetime | None, name: str) -> None:
    if value is not None and value.utcoffset() is None:
        raise ValueError(f"{name} must include a UTC offset, such as Z or +00:00")


class OperationsService:
    """Validates domain constraints and delegates fixed queries to repositories."""

    def __init__(self, db: PostgresDatabase) -> None:
        self.db = db

    def search_jobs(self, **filters: Any) -> dict[str, Any]:
        _require_timezone(filters.get("released_from"), "released_from")
        _require_timezone(filters.get("released_to"), "released_to")
        if filters.get("released_from") and filters.get("released_to") and filters["released_from"] > filters["released_to"]:
            raise ValueError("released_from must be earlier than or equal to released_to")
        return repository.search_jobs(self.db, **filters)

    def search_operations(self, **filters: Any) -> dict[str, Any]:
        return repository.search_operations(self.db, **filters)

    def get_job_evidence(self, shift_id: str, job_id: str, event_limit: int) -> dict[str, Any]:
        return repository.get_job_evidence(self.db, shift_id, job_id, event_limit)

    def search_dispatch_events(self, **filters: Any) -> dict[str, Any]:
        _require_timezone(filters.get("from_time"), "from_time")
        _require_timezone(filters.get("to_time"), "to_time")
        if filters.get("from_time") and filters.get("to_time") and filters["from_time"] > filters["to_time"]:
            raise ValueError("from_time must be earlier than or equal to to_time")
        return repository.search_dispatch_events(self.db, **filters)

    def search_robot_states(self, **filters: Any) -> dict[str, Any]:
        _require_timezone(filters.get("from_time"), "from_time")
        _require_timezone(filters.get("to_time"), "to_time")
        if filters.get("from_time") and filters.get("to_time") and filters["from_time"] > filters["to_time"]:
            raise ValueError("from_time must be earlier than or equal to to_time")
        if filters.get("charge_below") is not None and filters.get("battery_sensor") is None:
            raise ValueError("battery_sensor is required when charge_below is provided")
        return repository.search_robot_states(self.db, **filters)

    def get_shift_summary(self, shift_id: str) -> dict[str, Any]:
        return repository.get_shift_summary(self.db, shift_id)
