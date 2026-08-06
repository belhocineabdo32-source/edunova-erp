from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class StudentDTO:
    """Ratified read model (ADR-037 §4 — no version exposed at the API
    boundary, ADR-028 P4; tenant_id carried on every DTO, ADR-027)."""

    id: str
    tenant_id: str
    student_code: str
    first_name: str
    last_name: str
    gender: str
    birth_date: date | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    enrollment_date: date | None = None
    status: str = "ACTIVE"
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1