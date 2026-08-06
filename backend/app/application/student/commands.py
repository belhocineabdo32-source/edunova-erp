from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.command import Command
from app.domains.student.entities.student import Gender


@dataclass(frozen=True)
class CreateStudentCommand(Command):
    """Ratified command (ADR-037 §5) — POST /students.

    Tenant comes from the ambient ICurrentUser (ADR-027). Duplicate
    ``student_code`` within the tenant -> CONFLICT 409 (R-2 — legacy
    service-level parity; dual-enforced by the new live PG unique
    ``uq_students_school_id_student_code``). Created students land
    ``status=ACTIVE`` (legacy model default — the DTO carries no
    ``status`` field)."""

    tenant_id: str
    student_code: str
    first_name: str
    last_name: str
    gender: Gender
    birth_date: date | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    enrollment_date: date | None = None


@dataclass(frozen=True)
class UpdateStudentCommand(Command):
    """Ratified command (ADR-037 §5) — PUT /students/{id}.

    Field edits + the status lifecycle edge (deactivate replaces delete
    — ADR-037 R-1; reactivate restores). Deactivation is guarded at the
    application layer (ADR-037 R-3 deactivate-guard): a student
    referenced by any non-terminal Enrollment, any Admission request,
    or any Assessment roster row cannot be deactivated (raw COUNT probe
    -> ConflictError -> 409). Lifecycle is ACTIVE <-> INACTIVE ONLY —
    transitions between non-ACTIVE states are rejected (400 VALIDATION;
    no status machine, ADR-037 §5)."""

    tenant_id: str
    student_id: str
    student_code: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    gender: Gender | None = None
    birth_date: date | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    status: str | None = None