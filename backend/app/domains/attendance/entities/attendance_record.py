from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.attendance.events.attendance_recorded import AttendanceRecorded
from app.domains.attendance.exceptions import InvalidAttendanceConfigurationError
from app.domains.attendance.identifiers import AttendanceRecordId
from app.domains.attendance.value_objects.attendance_status import AttendanceStatus
from app.domains.shared.aggregate_root import AggregateRoot

_NOTES_MAX_LENGTH = 500  # production `attendance_records.notes` VARCHAR(500)


@dataclass(kw_only=True)
class AttendanceRecord(AggregateRoot[AttendanceRecordId]):
    """Production-anchored AttendanceRecord aggregate (ADR-032 §4.2) — 1:1
    with the live ``attendance_records`` table.

    One recorded status per (enrollment, session) — there is NO lifecycle
    (ADR-032 §5): no states, no transitions, no lock/correction/consumption
    concepts (vocabulary freeze §9). ``enrollment_id`` is FK identity to the
    Enrollment BC and ``session_id`` FK identity to LearningSession (this
    BC) — identity only, no navigation/ORM relationship in the domain layer.
    ``tenant_id`` == ``school_id`` (ADR-027 zero translation — mapper
    guarantees equality on every write).

    I-003: ``update_status()`` supports attendance corrections. The
    correction emits a NEW AttendanceRecorded event with a different
    event_id, carrying previous_status and incremented version. This
    follows the InboxProcessor design: corrections are NOT duplicates."""

    tenant_id: str
    enrollment_id: str
    session_id: str
    status: AttendanceStatus
    notes: str | None = None
    recorded_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        enrollment_id: str,
        session_id: str,
        status: AttendanceStatus,
        notes: str | None = None,
        recorded_at: datetime | None = None,
        recorded_by: str | None = None,
        attendance_id: AttendanceRecordId | None = None,
    ) -> AttendanceRecord:
        """Create a single attendance record (RecordAttendance — legacy
        surface parity). Invariants (enrollment ACTIVE, enrollment↔session
        group match, same-tenant ownership, per-(enrollment, session)
        uniqueness) are enforced at the application layer
        (``_AttendanceRecordValidator``, ADR-032 §4.4) + DB unique
        constraint — dual-enforced. No state machine, no transitions."""
        if notes is not None and len(notes) > _NOTES_MAX_LENGTH:
            raise InvalidAttendanceConfigurationError(
                f"notes must be at most {_NOTES_MAX_LENGTH} characters"
            )
        now = recorded_at or datetime.now(UTC)
        record = AttendanceRecord(
            id=attendance_id or AttendanceRecordId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            enrollment_id=enrollment_id,
            session_id=session_id,
            status=status,
            notes=notes,
            recorded_at=now,
        )
        record.record_event(
            AttendanceRecorded(
                aggregate_id=str(record.id),
                aggregate_type="AttendanceRecord",
                attendance_id=str(record.id),
                tenant_id=tenant_id,
                enrollment_id=enrollment_id,
                session_id=session_id,
                status=status.value,
                recorded_at=now.isoformat(),
                recorded_by=recorded_by,
                version=1,
            )
        )
        return record

    def update_status(
        self,
        new_status: AttendanceStatus,
        *,
        recorded_by: str | None = None,
        notes: str | None = None,
    ) -> None:
        """Correct the attendance status (I-003).

        Stores the previous status, updates to the new status,
        increments the version, and emits a NEW AttendanceRecorded
        event with a different event_id (not a duplicate).

        The emitted event carries:
        - previous_status: the status being corrected from
        - version: the incremented revision number

        This follows the InboxProcessor design: corrections carry a
        different event_id and are processed as new facts."""
        if notes is not None and len(notes) > _NOTES_MAX_LENGTH:
            raise InvalidAttendanceConfigurationError(
                f"notes must be at most {_NOTES_MAX_LENGTH} characters"
            )
        previous_status = self.status.value
        self.status = new_status
        if notes is not None:
            self.notes = notes
        self._increment_version()
        now = datetime.now(UTC)
        self.recorded_at = now
        self.record_event(
            AttendanceRecorded(
                aggregate_id=str(self.id),
                aggregate_type="AttendanceRecord",
                attendance_id=str(self.id),
                tenant_id=self.tenant_id,
                enrollment_id=self.enrollment_id,
                session_id=self.session_id,
                status=new_status.value,
                recorded_at=now.isoformat(),
                recorded_by=recorded_by,
                previous_status=previous_status,
                version=self._version,
            )
        )
