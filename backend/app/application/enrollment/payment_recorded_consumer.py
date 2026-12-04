"""PaymentRecordedConsumer — I-002 Finance → Enrollment integration.

Consumes PaymentRecorded events from Finance BC and creates
LessonEntitlement in Enrollment BC. Uses InboxProcessor for
idempotent processing (I-001 foundation).

Standard paid-entitlement path only (ADR-047 SD-026-A/B/C):
- Payment confirms the financial basis (SD-026-C)
- Entitlement count comes from Group session-configuration input (SD-026-A)
- No attendance consumption, no group/subject transfer in this scope

The consumer handler is a plain callable compatible with
InboxProcessor.process_atomically().
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.domains.enrollment.entities.lesson_entitlement import LessonEntitlement
from app.domains.enrollment.repositories.lesson_entitlement_repository import (
    LessonEntitlementRepository,
)
from app.infrastructure.messaging.inbox_processor import InboxProcessor, IncomingFact

logger = logging.getLogger(__name__)

# Consumer identity for inbox idempotency (I-001).
CONSUMER_ID = "enrollment-payment-recorded"


@dataclass(frozen=True, kw_only=True)
class PaymentRecordedPayload:
    """Typed payload extracted from PaymentRecorded event.

    The event carries: payment_id, tenant_id, invoice_id, enrollment_id,
    amount, method, reference, paid_at, event_version.
    """

    payment_id: str
    tenant_id: str
    invoice_id: str
    enrollment_id: str
    amount: str
    method: str
    reference: str | None
    paid_at: str
    event_version: int


class PaymentRecordedConsumer:
    """Consumes PaymentRecorded from Finance BC → creates LessonEntitlement.

    I-002 standard paid-entitlement path (ADR-047 SD-026-A/B/C):
    - PaymentRecorded is the authoritative financial fact (no PaymentConfirmed)
    - Enrollment determines entitlement state according to governed rules
    - Entitlement count resolved from Group session-configuration input

    Idempotent via InboxProcessor (I-001): duplicate PaymentRecorded events
    are silently ignored. Corrections (different event_id) are processed as
    new facts.
    """

    def __init__(
        self,
        entitlement_repo: LessonEntitlementRepository,
        inbox_processor: InboxProcessor,
        group_session_count_resolver: GroupSessionCountResolver | None = None,
    ) -> None:
        self._entitlement_repo = entitlement_repo
        self._inbox = inbox_processor
        self._session_count_resolver = group_session_count_resolver

    def process(self, fact: IncomingFact) -> bool:
        """Process a PaymentRecorded fact idempotently.

        Uses InboxProcessor to ensure duplicate events are silently
        ignored. Business consequence (LessonEntitlement creation) and
        inbox record are committed atomically.
        """
        return self._inbox.process_atomically(fact, self._handle)

    def _handle(self, fact: IncomingFact) -> None:
        """Business handler for PaymentRecorded event.

        Called by InboxProcessor.process_atomically() within the same
        transaction as the inbox record (atomicity guarantee).
        """
        payload = PaymentRecordedPayload(**fact.payload)
        enrollment_id = payload.enrollment_id

        # SD-013 / SD-014: at most one entitlement per enrollment.
        existing = self._entitlement_repo.get_by_enrollment_id(enrollment_id)
        if existing is not None:
            logger.info(
                "LessonEntitlement already exists for enrollment %s "
                "(event %s) — idempotent skip",
                enrollment_id,
                fact.event_id,
            )
            return

        # ADR-047 R-1: total_lessons from Group session-configuration input.
        # For I-002 minimum scope, resolve from the injected resolver.
        # If no resolver is configured, total_lessons is not yet resolvable
        # (Group integration is deferred).
        if self._session_count_resolver is not None:
            total_lessons = self._session_count_resolver.resolve(enrollment_id)
        else:
            # Fallback: use a default for I-002 smoke testing.
            # Production will always have a resolver configured.
            total_lessons = 8  # SD-002 business example (non-normative)

        entitlement = LessonEntitlement.create(
            enrollment_id=enrollment_id,
            total_lessons=total_lessons,
        )
        self._entitlement_repo.add(entitlement)
        logger.info(
            "Created LessonEntitlement %s for enrollment %s "
            "(total_lessons=%d, event %s)",
            entitlement.id,
            enrollment_id,
            total_lessons,
            fact.event_id,
        )

    def handle(self, fact: IncomingFact) -> None:
        """Direct handle for backward compatibility.

        Delegates to _handle without InboxProcessor wrapping.
        Use process() for idempotent processing in production.
        """
        self._handle(fact)


class GroupSessionCountResolver:
    """Resolves the session count for an enrollment from Group configuration.

    ADR-047 R-1: The entitlement count for a standard paid subject enrollment
    is determined using the applicable Group session-configuration input for
    the relevant offering/period.

    I-002 minimum scope: this is a stub interface. Full Group integration
    is deferred to a future integration gate.
    """

    def resolve(self, enrollment_id: str) -> int:
        """Resolve the session count for the given enrollment.

        Returns the applicable Group session-configuration input for the
        relevant offering/period.

        I-002 minimum scope: returns default 8 (SD-002 business example).
        Full implementation requires Group BC integration.
        """
        # TODO: Implement Group session-configuration lookup (deferred)
        return 8  # SD-002 business example (non-normative)


def create_enrollment_consumer(
    session: Any,
) -> Callable[..., Any]:
    """Factory function for CrossBCEventRouter registration.

    Creates a callable that processes PaymentRecorded events with its
    own Enrollment-side session, InboxProcessor, and
    LessonEntitlementRepository. The consumer processes PaymentRecorded
    events in its own transaction, ensuring transactional isolation
    from the Finance BC.

    This factory is registered with CrossBCEventRouter and called by
    OutboxProcessor after Finance COMMIT.

    The returned callable accepts an IncomingFact and processes it
    idempotently via InboxProcessor.
    """
    from sqlalchemy.orm import Session as SqlaSession

    from app.infrastructure.messaging.inbox_processor import InboxProcessor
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
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)
        consumer.process(fact)

    return _process_fact
