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
    on failed operations).

    I-003 extensions:
    - ``previous_status``: null on initial record, set on correction.
      Enables consumer-side state-transition validation.
    - ``version``: attendance record state revision (producer-side).
      Starts at 1, increments on each correction. Used by consumer
      for stale-fact rejection. This is NOT event_version (schema
      version) and NOT LessonEntitlement._version (optimistic
      concurrency)."""

    attendance_id: str
    tenant_id: str
    enrollment_id: str
    session_id: str
    status: str
    recorded_at: str
    recorded_by: str | None = None
    # I-003: correction support fields
    previous_status: str | None = None
    version: int = 1
