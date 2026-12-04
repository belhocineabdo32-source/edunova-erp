"""AttendanceFactConsumer — I-003 Attendance → Enrollment integration.

Consumes AttendanceRecorded events from Attendance BC and reconciles
LessonEntitlement in Enrollment BC. Uses InboxProcessor for idempotent
processing (I-001 foundation).

Attendance semantics (I-003 Technical Plan §4):
- PRESENT → CONSUMING → consumes one lesson
- LATE → CONSUMING → consumes one lesson
- EXCUSED → NON-CONSUMING → preserves entitlement
- ABSENT → NON-CONSUMING → does not consume entitlement

Corrections are state reconciliation:
- NON-CONSUMING → CONSUMING = consume one
- CONSUMING → NON-CONSUMING = release one
- Same category = no balance change

Per-record reconciliation state:
- AttendanceConsequence tracks each attendance record independently
- Multi-session independence: A1 v1 and A2 v1 are processed independently
- Out-of-order handling: version-based stale-fact rejection
- Duplicate handling: InboxProcessor event_id check

The consumer handler is a plain callable compatible with
InboxProcessor.process_atomically().
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.domains.enrollment.entities.attendance_consequence import (
    CONSUMING_STATUSES,
    AttendanceConsequence,
)
from app.domains.enrollment.repositories.attendance_consequence_repository import (
    AttendanceConsequenceRepository,
)
from app.domains.enrollment.repositories.lesson_entitlement_repository import (
    LessonEntitlementRepository,
)
from app.infrastructure.messaging.inbox_processor import InboxProcessor, IncomingFact

logger = logging.getLogger(__name__)

# Consumer identity for inbox idempotency (I-001).
CONSUMER_ID = "enrollment-attendance-recorded"


@dataclass(frozen=True, kw_only=True)
class AttendanceFactPayload:
    """Typed payload extracted from AttendanceRecorded event.

    The event carries: attendance_id, tenant_id, enrollment_id,
    session_id, status, previous_status, recorded_at, recorded_by,
    version.
    """

    attendance_id: str
    tenant_id: str
    enrollment_id: str
    session_id: str
    status: str
    previous_status: str | None
    recorded_at: str
    recorded_by: str | None
    version: int


class AttendanceFactConsumer:
    """Consumes AttendanceRecorded from Attendance BC → reconciles LessonEntitlement.

    I-003 Attendance → Enrollment integration:
    - AttendanceRecorded is the authoritative attendance fact
    - Enrollment interprets the fact and applies the entitlement consequence
    - Per-attendance-record reconciliation state via AttendanceConsequence

    Idempotent via InboxProcessor (I-001): duplicate AttendanceRecorded events
    are silently ignored. Corrections (different event_id) are processed as
    new facts.

    State reconciliation (I-003 Technical Plan §4.2):
    - CONSUMING → CONSUMING = no change
    - NON-CONSUMING → NON-CONSUMING = no change
    - NON-CONSUMING → CONSUMING = consume one
    - CONSUMING → NON-CONSUMING = release one
    """

    def __init__(
        self,
        entitlement_repo: LessonEntitlementRepository,
        consequence_repo: AttendanceConsequenceRepository,
        inbox_processor: InboxProcessor,
    ) -> None:
        self._entitlement_repo = entitlement_repo
        self._consequence_repo = consequence_repo
        self._inbox = inbox_processor

    def process(self, fact: IncomingFact) -> bool:
        """Process an AttendanceRecorded fact idempotently.

        Uses InboxProcessor to ensure duplicate events are silently
        ignored. Business consequence (LessonEntitlement reconciliation +
        AttendanceConsequence update) and inbox record are committed
        atomically.
        """
        return self._inbox.process_atomically(fact, self._handle)

    def _handle(self, fact: IncomingFact) -> None:
        """Business handler for AttendanceRecorded event.

        Called by InboxProcessor.process_atomically() within the same
        transaction as the inbox record (atomicity guarantee).

        Classification logic:
        1. No consequence found → initial record → compute from status
        2. Consequence found, version > last_version → correction → reconcile
        3. Consequence found, version == last_version → skip (defensive)
        4. Consequence found, version < last_version → stale → skip
        """
        payload = AttendanceFactPayload(**fact.payload)
        attendance_id = payload.attendance_id

        # Load existing consequence (per-attendance-record state)
        consequence = self._consequence_repo.get_by_attendance_id(attendance_id)

        if consequence is None:
            # Initial record: no prior consequence
            consequence = self._initial_record(payload)
        else:
            # Existing consequence: classify the incoming fact
            classification = consequence.classify_event(
                payload.status, payload.version,
            )

            if classification == "SKIP":
                logger.debug(
                    "Duplicate attendance version %d for %s (event %s) — skip",
                    payload.version,
                    attendance_id,
                    fact.event_id,
                )
                return

            if classification == "STALE":
                logger.info(
                    "Stale attendance fact: %s version %d < consequence version %d "
                    "(event %s) — reject",
                    attendance_id,
                    payload.version,
                    consequence.last_version,
                    fact.event_id,
                )
                return

            # classification == "APPLY": correction
            consequence = self._apply_correction(
                consequence, payload, fact.event_id,
            )

    def _initial_record(
        self, payload: AttendanceFactPayload,
    ) -> AttendanceConsequence:
        """Handle initial attendance record (no prior consequence).

        Creates AttendanceConsequence and consumes lesson if status
        is CONSUMING (PRESENT/LATE).
        """
        # Create consequence
        consequence = AttendanceConsequence.create(
            attendance_id=payload.attendance_id,
            enrollment_id=payload.enrollment_id,
            session_id=payload.session_id,
            status=payload.status,
            version=payload.version,
        )
        self._consequence_repo.add(consequence)

        # Apply entitlement consequence
        if payload.status in CONSUMING_STATUSES:
            entitlement = self._entitlement_repo.get_by_enrollment_id(
                payload.enrollment_id,
            )
            if entitlement is not None:
                entitlement.consume_lesson()
                self._entitlement_repo.update(entitlement)
                logger.info(
                    "Consumed lesson for enrollment %s "
                    "(attendance %s, status %s, event %s)",
                    payload.enrollment_id,
                    payload.attendance_id,
                    payload.status,
                    payload.attendance_id,
                )
            else:
                logger.warning(
                    "No LessonEntitlement found for enrollment %s "
                    "(attendance %s) — consequence recorded but "
                    "entitlement not consumed",
                    payload.enrollment_id,
                    payload.attendance_id,
                )

        return consequence

    def _apply_correction(
        self,
        consequence: AttendanceConsequence,
        payload: AttendanceFactPayload,
        event_id: str,
    ) -> AttendanceConsequence:
        """Handle attendance correction (existing consequence).

        Reconciles the state transition and applies the consumption
        delta to LessonEntitlement.
        """
        delta = consequence.reconcile(payload.status, payload.version)

        # Update consequence in repository
        self._consequence_repo.update(consequence)

        # Apply entitlement delta
        if delta != 0:
            entitlement = self._entitlement_repo.get_by_enrollment_id(
                payload.enrollment_id,
            )
            if entitlement is not None:
                if delta > 0:
                    entitlement.consume_lesson()
                    logger.info(
                        "Consumed lesson for enrollment %s "
                        "(correction %s, %s → %s, event %s)",
                        payload.enrollment_id,
                        payload.attendance_id,
                        consequence.last_applied_status,
                        payload.status,
                        event_id,
                    )
                else:
                    entitlement.release_lesson()
                    logger.info(
                        "Released lesson for enrollment %s "
                        "(correction %s, %s → %s, event %s)",
                        payload.enrollment_id,
                        payload.attendance_id,
                        consequence.last_applied_status,
                        payload.status,
                        event_id,
                    )
                self._entitlement_repo.update(entitlement)
            else:
                logger.warning(
                    "No LessonEntitlement found for enrollment %s "
                    "(correction %s) — consequence recorded but "
                    "entitlement not updated",
                    payload.enrollment_id,
                    payload.attendance_id,
                )

        return consequence

    def handle(self, fact: IncomingFact) -> None:
        """Direct handle for backward compatibility.

        Delegates to _handle without InboxProcessor wrapping.
        Use process() for idempotent processing in production.
        """
        self._handle(fact)


def create_attendance_consumer(
    session: Any,
) -> Callable[..., Any]:
    """Factory function for CrossBCEventRouter registration.

    Creates a callable that processes AttendanceRecorded events with its
    own Enrollment-side session, InboxProcessor, LessonEntitlementRepository,
    and AttendanceConsequenceRepository. The consumer processes
    AttendanceRecorded events in its own transaction, ensuring transactional
    isolation from the Attendance BC.

    This factory is registered with CrossBCEventRouter and called by
    OutboxProcessor after Attendance COMMIT.

    The returned callable accepts an IncomingFact and processes it
    idempotently via InboxProcessor.
    """
    from sqlalchemy.orm import Session as SqlaSession

    from app.infrastructure.messaging.inbox_processor import InboxProcessor
    from app.infrastructure.persistence.enrollment.attendance_consequence_repository import (
        SqlAlchemyAttendanceConsequenceRepository,
    )
    from app.infrastructure.persistence.enrollment.lesson_entitlement_repository import (
        SqlAlchemyLessonEntitlementRepository,
    )
    from app.infrastructure.persistence.outbox.inbox_repository import (
        SqlAlchemyInboxProcessedFactRepository,
    )

    sqlalchemy_session: SqlaSession = session  # type: ignore[assignment]

    def _process_fact(fact: IncomingFact) -> None:
        # tenant_id is extracted from the fact (comes from the outbox
        # entry's tenant_id field).
        tenant_id = fact.tenant_id
        inbox_repo = SqlAlchemyInboxProcessedFactRepository(
            sqlalchemy_session, tenant_id,
        )
        entitlement_repo = SqlAlchemyLessonEntitlementRepository(
            sqlalchemy_session, tenant_id,
        )
        consequence_repo = SqlAlchemyAttendanceConsequenceRepository(
            sqlalchemy_session, tenant_id,
        )
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = AttendanceFactConsumer(
            entitlement_repo, consequence_repo, inbox_processor,
        )
        consumer.process(fact)

    return _process_fact
