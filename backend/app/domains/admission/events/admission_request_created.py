from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AdmissionRequestCreated(DomainEvent):
    """ADR-033 §10 v1 — ratified payload. Published post-commit by the
    CreateAdmissionRequest handler (no phantom events on failed
    operations). ``program_id``/``level_id`` are the FK identity anchors
    (R-2 — no snapshots); ``student_id`` is empty-safe (set when the
    applicant already exists as a student); applicant seed data is
    captured at request time (R-4 — never a second person record)."""

    admission_id: str
    tenant_id: str
    program_id: str
    level_id: str
    first_name: str
    last_name: str
    email: str | None = None
    phone: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    student_id: str | None = None
    first_name_ar: str | None = None
    last_name_ar: str | None = None