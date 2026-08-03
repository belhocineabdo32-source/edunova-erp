from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.application.command import Command
from app.domains.attendance.value_objects.attendance_status import AttendanceStatus


@dataclass(frozen=True)
class CreateLearningSessionCommand(Command):
    """Legacy surface parity (ADR-032 §5) — POST /sessions.

    Tenant comes from the ambient ICurrentUser (ADR-027); group existence +
    same-tenant is enforced by ``_LearningSessionReferenceValidator``
    (legacy parity → 404)."""

    tenant_id: str
    group_id: str
    starts_at: datetime
    duration_minutes: int
    room: str | None = None
    lesson: str | None = None
    homework: str | None = None
    notes: str | None = None


@dataclass(frozen=True)
class RecordAttendanceCommand(Command):
    """Legacy surface parity (ADR-032 §5) — POST /attendance.

    All four legacy invariants are enforced by
    ``_AttendanceRecordValidator`` (ADR-032 §4.4): same-tenant references
    (404), enrollment ACTIVE (409), enrollment↔session group match (422),
    per-(enrollment, session) uniqueness (409, dual-enforced with the
    production unique index)."""

    tenant_id: str
    enrollment_id: str
    session_id: str
    status: AttendanceStatus
    notes: str | None = None
    recorded_by: str | None = None
