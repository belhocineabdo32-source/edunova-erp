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

    All legacy invariants are enforced by
    ``_AttendanceRecordValidator`` (ADR-032 §4.4): same-tenant references
    (404), enrollment ACTIVE (409), enrollment↔session group match (422),
    future session (422), per-(enrollment, session) uniqueness (409,
    dual-enforced with the production unique index)."""

    tenant_id: str
    enrollment_id: str
    session_id: str
    status: AttendanceStatus
    notes: str | None = None
    recorded_by: str | None = None


@dataclass(frozen=True)
class AttendanceEntry:
    """One roster line of a bulk save (ACT-12). Carries no session anchor of
    its own - the session belongs to the batch (A-2), so a batch can never
    span sessions."""

    enrollment_id: str
    status: AttendanceStatus
    notes: str | None = None


@dataclass(frozen=True)
class RecordAttendanceBatchCommand(Command):
    """ACT-12 (A-6) - record the roster of ONE session in a single unit of
    work, so a register is never half-recorded.

    Adds no rule. Every entry is admitted or refused by exactly the same
    invariants ``_AttendanceRecordValidator`` already enforces for
    ``RecordAttendanceCommand`` (ADR-032 4.4), in payload order, with the
    same failure codes. The only difference is the commit boundary: the whole
    roster lands, or none of it does.

    An entry whose (enrollment, session) pair is already recorded is a
    CONFLICT - it is NEVER an update. Attendance corrections are rejected
    vocabulary (A-3, OUT_OF_SCOPE under ADR-032), and a bulk route that
    overwrote an existing value would implement them under another name.
    """

    tenant_id: str
    session_id: str
    entries: tuple[AttendanceEntry, ...]
    recorded_by: str | None = None
