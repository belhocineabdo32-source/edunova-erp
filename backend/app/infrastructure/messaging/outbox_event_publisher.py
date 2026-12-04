"""OutboxEventPublisher — I-001 foundation.

Writes domain events to the outbox table within the SAME transaction
as the business state. This is the key to the transactional outbox pattern:

    BUSINESS STATE COMMITTED + OUTBOX FACT COMMITTED
    or
    BOTH ROLLED BACK

The publisher implements EventPublisher so it can be injected wherever
InMemoryEventPublisher was previously used. The difference:
- InMemoryEventPublisher: synchronous in-process dispatch (tests only)
- OutboxEventPublisher: durable persistence within the DB transaction

After commit, a separate OutboxProcessor polls and publishes entries.
"""

from __future__ import annotations

from collections.abc import Callable

from app.application.event_publisher import EventPublisher
from app.application.transactional_publisher import TransactionalPublisher
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.outbox.outbox_entry import OutboxEntry
from app.domains.shared.outbox.outbox_repository import OutboxEntryRepository


class OutboxEventPublisher(EventPublisher, TransactionalPublisher):
    """EventPublisher that persists events to the outbox table.

    Used in production to ensure events are atomically committed with
    business state. A separate processor publishes entries after commit.

    The subscribe() method is a no-op — subscription semantics belong to
    the OutboxProcessor, not the publisher.
    """

    def __init__(self, outbox_repository: OutboxEntryRepository) -> None:
        self._outbox = outbox_repository

    def publish(self, event: DomainEvent) -> None:
        tenant_id = self._extract_tenant_id(event)
        entry = OutboxEntry.from_domain_event(event, tenant_id=tenant_id)
        self._outbox.add(entry)

    def publish_many(self, events: list[DomainEvent]) -> None:
        for event in events:
            tenant_id = self._extract_tenant_id(event)
            entry = OutboxEntry.from_domain_event(event, tenant_id=tenant_id)
            self._outbox.add(entry)

    @staticmethod
    def _extract_tenant_id(event: DomainEvent) -> str:
        """Extract tenant_id from event if present, else empty string.

        Events like PaymentRecorded and AttendanceRecorded carry tenant_id.
        The outbox entry is written within the same transaction, so the
        tenant_id is available at write time.
        """
        return getattr(event, "tenant_id", "") or ""

    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler: Callable[[DomainEvent], None],
    ) -> None:
        # Subscription is handled by OutboxProcessor, not the publisher.
        # No-op for outbox mode.
        pass

    def publish_outbox(self, event: DomainEvent) -> None:
        """TransactionalPublisher structural marker.

        Exists solely so that ``isinstance(publisher, TransactionalPublisher)``
        returns True for this class. Never called directly by the dispatcher —
        the dispatcher uses ``publish_many()`` for the actual outbox write.
        """
        self.publish(event)
