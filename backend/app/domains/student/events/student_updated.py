from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class StudentUpdated(DomainEvent):
    """ADR-037 §7 v1 — ratified payload. Field edits on an existing
    student (student_code/identity/contact/guardian attributes) — posted
    post-commit by the UpdateStudentHandler. ``status`` transitions are
    their own events (StudentActivated / StudentDeactivated)."""

    student_id: str
    tenant_id: str
    student_code: str
    first_name: str
    last_name: str
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    gender: str
    birth_date: object | None
    email: str | None
    phone: str | None
    address: str | None
    guardian_name: str | None
    guardian_phone: str | None
    enrollment_date: object
    status: str