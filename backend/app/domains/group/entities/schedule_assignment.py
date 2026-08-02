from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class ScheduleAssignment(Entity[UUID]):
    days: tuple[str, ...] = ()
    time_slot: str = ""
    room: str = ""
    assigned_at: datetime | None = None
    assigned_by: str = ""
