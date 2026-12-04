"""AttendanceConsequence — I-003 Attendance → Enrollment reconciliation state.

Enrollment-owned entity that tracks the processing state for each
individual attendance record. Enables:
- Per-record stale-fact rejection (version check)
- State-transition-based consequence computation
- Multi-session independence
- Out-of-order fact handling

This entity does NOT query the Attendance BC. It relies entirely
on the event payload and its own persisted state.

Architecture:
    AttendanceConsequence is Enrollment reconciliation state.
    It is NOT a second owner of AttendanceRecord.
    It stores only the Enrollment-side reconciliation state necessary
    to know what attendance consequence has already been applied for
    a specific attendance record.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.shared.aggregate_root import AggregateRoot

# State categories for consequence computation (I-003 Technical Plan §4.1)
CONSUMING_STATUSES = frozenset({"PRESENT", "LATE"})
NON_CONSUMING_STATUSES = frozenset({"EXCUSED", "ABSENT"})


def _status_category(status: str) -> str:
    """Return the state category for a given attendance status.

    CONSUMING: PRESENT, LATE — these consume entitlement.
    NON_CONSUMING: EXCUSED, ABSENT — these preserve entitlement.
    """
    if status in CONSUMING_STATUSES:
        return "CONSUMING"
    if status in NON_CONSUMING_STATUSES:
        return "NON-CONSUMING"
    raise ValueError(f"Unknown attendance status: {status}")


class AttendanceConsequenceId(str):
    """Strongly typed attendance-consequence identifier (I-003)."""


@dataclass(kw_only=True)
class AttendanceConsequence(AggregateRoot[AttendanceConsequenceId]):
    """Per-attendance-record reconciliation state (Enrollment-owned).

    Tracks what the Enrollment BC has applied for each individual
    attendance record. One row per attendance record per tenant.

    Fields:
        attendance_id: identity of the attendance record (producer-side)
        enrollment_id: FK correlation (same as LessonEntitlement)
        session_id: FK correlation (from event)
        last_applied_status: last status applied by consumer
        last_version: last attendance revision processed

    Lifecycle:
        1. No consequence found → initial record → compute from status
        2. Consequence found, version < event.version → correction → reconcile
        3. Consequence found, version == event.version → duplicate → skip
        4. Consequence found, version > event.version → stale → reject
    """

    attendance_id: str
    enrollment_id: str
    session_id: str
    last_applied_status: str
    last_version: int
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        attendance_id: str,
        enrollment_id: str,
        session_id: str,
        status: str,
        version: int = 1,
    ) -> AttendanceConsequence:
        """Create a new attendance consequence (initial record).

        Called when no prior consequence exists for this attendance_id.
        """
        _status_category(status)  # validate
        now = datetime.now(UTC)
        return AttendanceConsequence(
            id=AttendanceConsequenceId(str(uuid.uuid4())),
            attendance_id=attendance_id,
            enrollment_id=enrollment_id,
            session_id=session_id,
            last_applied_status=status,
            last_version=version,
            created_at=now,
            updated_at=now,
        )

    def classify_event(
        self,
        incoming_status: str,
        incoming_version: int,
    ) -> str:
        """Classify an incoming attendance fact against this consequence.

        Returns one of:
            "APPLY" — process this fact (new or correction)
            "SKIP" — duplicate (same version already processed)
            "STALE" — older version, reject

        The classification logic:
            incoming_version > last_version → APPLY (current)
            incoming_version == last_version → SKIP (duplicate)
            incoming_version < last_version → STALE (older revision)
        """
        if incoming_version > self.last_version:
            return "APPLY"
        if incoming_version == self.last_version:
            return "SKIP"
        return "STALE"

    def reconcile(
        self,
        incoming_status: str,
        incoming_version: int,
    ) -> int:
        """Reconcile the incoming attendance fact with the current state.

        Returns the consumption delta:
            +1 = consume one lesson (NON-CONSUMING → CONSUMING)
            -1 = release one lesson (CONSUMING → NON-CONSUMING)
             0 = no balance change (same category)

        Side effect: updates last_applied_status and last_version.

        This is a pure state-transition model:
            PRESENT/LATE = CONSUMING
            EXCUSED/ABSENT = NON-CONSUMING
            Compare categories → derive delta
        """
        classification = self.classify_event(incoming_status, incoming_version)
        if classification != "APPLY":
            raise ValueError(
                f"Cannot reconcile: classification is {classification}, "
                f"expected APPLY"
            )

        old_category = _status_category(self.last_applied_status)
        new_category = _status_category(incoming_status)

        # State-transition delta (I-003 Technical Plan §4.2)
        if old_category == "NON-CONSUMING" and new_category == "CONSUMING":
            delta = 1  # consume one
        elif old_category == "CONSUMING" and new_category == "NON-CONSUMING":
            delta = -1  # release one
        else:
            delta = 0  # same category, no change

        # Update state
        self.last_applied_status = incoming_status
        self.last_version = incoming_version
        self.updated_at = datetime.now(UTC)

        return delta
