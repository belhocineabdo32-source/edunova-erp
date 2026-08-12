from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TeacherCreated(DomainEvent):
    """ADR-041 §17 — ratified v1 payload, certified BC event convention
    (tenant-aware, post-commit only — no phantom events on failed
    operations). ``user_id`` is the legacy ``users`` anchor FK
    (IDENTITY/LEGACY ANCHOR — ADR-041 §9/RT-4, retained). ``email`` is
    the Identity-owned business mirror; identity authority unchanged.
    Created teachers land ``is_active=true`` (legacy schema default)."""

    teacher_id: str
    tenant_id: str
    user_id: str
    employee_code: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    specialization: str | None
    qualification: str | None
    hire_date: date | None
    salary: Decimal | None
    is_active: bool
