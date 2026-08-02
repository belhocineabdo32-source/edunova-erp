from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class ContactAttempt(Entity[UUID]):
    attempted_at: datetime | None = None
    result: str = ""
    notes: str = ""
