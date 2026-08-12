from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True)
class TeacherDTO:
    """Ratified read model (ADR-041 §11) — ``version`` never exposed at
    the API boundary (classes precedent, ADR-028 P4); ``tenant_id``
    carried on every DTO (ADR-027); ``user_id`` = the legacy ``users``
    anchor FK (IDENTITY/LEGACY ANCHOR — RT-4, retained); ``is_active``
    is the authoritative reporting source (RT-6)."""

    id: str
    tenant_id: str
    user_id: str
    employee_code: str
    first_name: str
    last_name: str
    email: str
    phone: str | None = None
    specialization: str | None = None
    qualification: str | None = None
    hire_date: date | None = None
    salary: Decimal | None = None
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1
