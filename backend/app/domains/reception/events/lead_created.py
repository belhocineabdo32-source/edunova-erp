from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class LeadCreated:
    lead_id: str
    school_id: str
    first_name: str
    last_name: str
    guardian_name: str
    phone_number: str
    student_age: int
    interested_programs: tuple[str, ...]
    occurred_on: datetime = field(default_factory=lambda: datetime.now(UTC))
