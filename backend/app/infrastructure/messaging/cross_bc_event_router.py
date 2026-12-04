"""CrossBCEventRouter — I-002 cross-BC event delivery foundation.

Routes outbox entries to the appropriate BC consumer after Finance COMMIT.
The OutboxProcessor polls pending entries and calls the router for each
entry. The router looks up the consumer by event_type and invokes it
within its own BC-side transaction.

Architecture:
    Finance COMMIT → OutboxProcessor → CrossBCEventRouter → Consumer
    (Finance transaction)   (background)    (routing)    (BC transaction)

Each consumer runs in its own DB session/transaction, ensuring
transactional isolation between BCs. No distributed transactions.

Invariant:
    Outbox entry persisted → Consumer eventually invoked
    Consumer failure → Entry stays PENDING for retry
    Duplicate delivery → InboxProcessor suppresses
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.domains.shared.outbox.outbox_entry import OutboxEntry
from app.infrastructure.messaging.inbox_processor import IncomingFact

logger = logging.getLogger(__name__)

# Type alias for consumer factory functions.
# A consumer factory receives a Session and returns a callable
# that processes an IncomingFact.
ConsumerFactory = Callable[[Session], Callable[[IncomingFact], None]]


class CrossBCEventRouter:
    """Routes outbox entries to BC consumers by event_type.

    Usage:
        router = CrossBCEventRouter()
        router.register("PaymentRecorded", enrollment_consumer_factory)

        # Called by OutboxProcessor:
        router.route(entry, session_factory)

    The session_factory creates a new DB session for each consumer
    invocation, ensuring transactional isolation between BCs.
    """

    def __init__(self) -> None:
        self._factories: dict[str, ConsumerFactory] = {}

    def register(self, event_type: str, factory: ConsumerFactory) -> None:
        """Register a consumer factory for an event type.

        The factory receives a Session and returns a callable that
        processes an IncomingFact. This ensures the consumer runs
        in its own transaction.
        """
        if event_type in self._factories:
            logger.warning(
                "Overwriting consumer factory for event_type %s",
                event_type,
            )
        self._factories[event_type] = factory

    def has_consumer(self, event_type: str) -> bool:
        """Check if a consumer is registered for the event type."""
        return event_type in self._factories

    def route(
        self,
        entry: OutboxEntry,
        session_factory: Callable[[], Session],
    ) -> bool:
        """Route an outbox entry to its registered consumer.

        Opens a new session from session_factory, creates the consumer
        via the registered factory, and invokes it. The consumer's
        business consequence and InboxProcessor record are committed
        atomically within the consumer's session.

        Returns True if a consumer was invoked, False if no consumer
        is registered for this event_type.
        """
        factory = self._factories.get(entry.event_type)
        if factory is None:
            logger.debug(
                "No consumer registered for event_type %s (entry %s)",
                entry.event_type,
                entry.id,
            )
            return False

        session = session_factory()
        try:
            consumer = factory(session)
            fact = self._entry_to_fact(entry)
            consumer(fact)
            session.commit()
            logger.info(
                "Delivered %s (entry %s) to consumer",
                entry.event_type,
                entry.id,
            )
            return True
        except Exception:
            session.rollback()
            logger.exception(
                "Consumer failed for %s (entry %s)",
                entry.event_type,
                entry.id,
            )
            raise
        finally:
            session.close()

    @staticmethod
    def _entry_to_fact(entry: OutboxEntry) -> IncomingFact:
        """Convert an OutboxEntry to an IncomingFact for consumer processing."""
        return IncomingFact(
            event_id=entry.event_id,
            event_type=entry.event_type,
            tenant_id=entry.tenant_id,
            payload=entry.payload,
        )
