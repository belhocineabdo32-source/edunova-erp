from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class CapacityHistoryEntry(Entity[UUID]):
    capacity: int = 0
    reason: str = ""
    changed_at: datetime | None = None
    changed_by: str = ""
