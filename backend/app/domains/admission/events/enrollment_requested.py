from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class EnrollmentRequested(DomainEvent):
    """ADR-033 §8/§10 v1 — the CONFIRMED-HANDOFF record (not a trigger):
    published post-commit by the RequestEnrollment handler ONLY after the
    intake confirmed the enrollment row exists (same-tenant probe on
    ``enrollment_id``; the Enrollment BC creates the row through its own
    ratified surface — Admission never writes ``students``/``enrollments``,
    ADR-033 §8). Replayable: ``student_id``/``enrollment_id`` are the
    produced identities; applicant seed data captured at request time."""

    admission_id: str
    tenant_id: str
    program_id: str
    level_id: str
    student_id: str
    enrollment_id: str
    first_name: str
    last_name: str
    email: str | None = None
    phone: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None