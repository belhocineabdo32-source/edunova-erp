from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class StudentCreated(DomainEvent):
    """ADR-037 §7 v1 — ratified payload. Published post-commit by the
    CreateStudentHandler (no phantom events on failed operations).
    ``student_code`` uniqueness is enforced at the application layer
    (ConflictError -> 409) and by the live PG unique constraint
    ``uq_students_school_id_student_code`` (R-2 — dual enforcement).
    Created students land ``status=ACTIVE`` (legacy model default)."""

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
