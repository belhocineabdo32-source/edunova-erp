from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class StudentWaitlisted:
    admission_id: str
    school_id: str
    reason: str | None
    occurred_on: datetime = field(default_factory=lambda: datetime.now(UTC))
