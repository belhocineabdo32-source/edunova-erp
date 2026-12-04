"""TransactionalPublisher — capability marker for outbox publishers.

I-001 Hardening: DomainEventDispatcher must choose between two commit
strategies WITHOUT depending on concrete infrastructure class names.

This Protocol expresses the capability:

    "This publisher persists events within the producer transaction,
     so the dispatcher must write events BEFORE commit."

OutboxEventPublisher satisfies this protocol (events go to the outbox
table within the same DB transaction as business state).

InMemoryEventPublisher does NOT satisfy it — it lacks the required
``publish_outbox`` method, so isinstance() returns False.

The dispatcher uses ``isinstance(publisher, TransactionalPublisher)`` to
branch. No Application→Infrastructure import is required.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.domains.shared.domain_event import DomainEvent


@runtime_checkable
class TransactionalPublisher(Protocol):
    """Capability: publisher persists events within the UoW transaction.

    Implementing this protocol signals to DomainEventDispatcher that:

    1. publish_many() must be called BEFORE uow.commit()
    2. Events will be committed atomically with business state
    3. A separate processor publishes entries after commit

    The ``publish_outbox`` method is the structural marker that enables
    ``isinstance()`` detection. It is never called directly — the
    dispatcher calls ``publish_many()`` as it always has.
    """

    def publish_outbox(self, event: DomainEvent) -> None:
        """Structural marker — persists one event within the UoW transaction.

        Not called by the dispatcher. Exists solely so that
        ``isinstance(publisher, TransactionalPublisher)`` returns True
        for outbox publishers and False for in-memory publishers.
        """
        ...
