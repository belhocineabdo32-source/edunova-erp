from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AttendanceRecorded(DomainEvent):
    """ADR-032 §7 v1 — ratified payload (attendance_id + tenant_id ambient
    context; ADR-029 §7.3 analog; BCMP-002/003/004 pattern). Identity
    vocabulary is production-only: enrollment_id/session_id — no lesson_id,
    no student_id (R-6, vocabulary freeze §9). ``recorded_by`` is the
    ambient ICurrentUser identity (no production actor column; empty-safe).
    Published post-commit by the RecordAttendance handler (no phantom events
    on failed operations)."""

    attendance_id: str
    tenant_id: str
    enrollment_id: str
    session_id: str
    status: str
    recorded_at: str
    recorded_by: str | None = None
