from __future__ import annotations

from dataclasses import dataclass

from app.application.command import Command


@dataclass(frozen=True)
class CreateAdmissionRequestCommand(Command):
    """Ratified command (ADR-033 §7) — POST /admission-requests.

    Tenant comes from the ambient ICurrentUser (ADR-027). Program/level
    (and optional student) same-tenant existence is enforced by
    ``_AdmissionReferenceValidator`` (ADR-033 §5.4 — parity 404).
    Applicant/guardian fields are capture-only seed data shaped to the
    production ``students`` columns (ADR-033 §5.2) — no Person/Guardian
    entities, no program/level snapshots (R-2/R-4)."""

    tenant_id: str
    first_name: str
    last_name: str
    program_id: str
    level_id: str
    email: str | None = None
    phone: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    student_id: str | None = None


@dataclass(frozen=True)
class CancelAdmissionRequestCommand(Command):
    """Ratified command (ADR-033 §7) — POST /admission-requests/{id}/cancel.

    NEW -> CANCELLED (terminal). ``cancelled_by`` is the ambient ICurrentUser
    identity (empty-safe)."""

    tenant_id: str
    request_id: str
    cancelled_by: str | None = None


@dataclass(frozen=True)
class RequestEnrollmentCommand(Command):
    """Ratified terminal command (ADR-033 §7/§8) —
    POST /admission-requests/{id}/enroll.

    NEW -> ENROLLED — fires ONLY on confirmed enrollment intake: the
    handler probes the enrollment row (exists + same-tenant + student/
    program/level match) before the transition; the enrollment row is
    created through the Enrollment BC's OWN ratified surface (never by
    Admission — no duplicated ownership). ``student_id`` is empty-safe:
    the enrollment row's student is the source of truth (the request's
    captured student_id must match when present)."""

    tenant_id: str
    request_id: str
    enrollment_id: str
    student_id: str | None = None
    enrolled_by: str | None = None


@dataclass(frozen=True)
class AddAdmissionNoteCommand(Command):
    """Ratified supporting command (ADR-033 §7) —
    POST /admission-requests/{id}/notes.

    Lifecycle-neutral (no status change); no event in the ratified catalog
    (ADR-033 §10). Content <= 2000."""

    tenant_id: str
    request_id: str
    content: str
    created_by: str | None = None