from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TeacherUpdated(DomainEvent):
    """ADR-041 §17 — profile/business edit event (certified convention:
    no lifecycle fields; deactivation/reactivation publish their own
    events). ``version`` reflects the post-update aggregate version."""

    teacher_id: str
    tenant_id: str
    user_id: str
    employee_code: str
    first_name: str
    last_name: str
    phone: str | None
    specialization: str | None
    qualification: str | None
    hire_date: date | None
    salary: Decimal | None
    version: int
