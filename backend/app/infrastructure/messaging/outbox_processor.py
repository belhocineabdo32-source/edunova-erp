"""OutboxProcessor — I-001 foundation, I-002 cross-BC delivery extension.

Polls the outbox for PENDING entries and publishes them.
After successful publication, marks entries as PUBLISHED.
On failure, marks entries as FAILED for retry visibility.

This runs OUTSIDE the producer BC transaction — after commit.
It is the reliable publisher component of TD-009:
    Transactional Outbox + Reliable Publisher + Idempotent Consumer

The processor is idempotent: re-processing a PUBLISHED entry is a no-op.
Permanent divergence is prohibited: failed entries remain visible for recovery.

I-002 extension: accepts an optional CrossBCEventRouter for cross-BC
event delivery. When a router is configured, entries are routed to
BC consumers via the router. When no router is configured, the
legacy EventPublisher behavior is used.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from app.application.event_publisher import EventPublisher
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.outbox.outbox_entry import OutboxEntry
from app.domains.shared.outbox.outbox_repository import OutboxEntryRepository

if TYPE_CHECKING:
    from app.infrastructure.messaging.cross_bc_event_router import (
        CrossBCEventRouter,
    )

logger = logging.getLogger(__name__)


class OutboxProcessor:
    """Polls outbox entries and publishes them via EventPublisher.

    Usage (legacy):
        processor = OutboxProcessor(outbox_repo, publisher)
        processor.process_batch(tenant_id="school-1", batch_size=100)

    Usage (I-002 cross-BC):
        processor = OutboxProcessor(outbox_repo, publisher, router=bc_router)
        processor.process_batch(tenant_id="school-1", batch_size=100)

    The processor uses the same session as the outbox repository to
    ensure consistency when marking entries as published.

    When a CrossBCEventRouter is configured, entries are routed to
    BC consumers via the router. The router opens a new session for
    each consumer invocation, ensuring transactional isolation.
    """

    def __init__(
        self,
        outbox_repository: OutboxEntryRepository,
        publisher: EventPublisher,
        batch_size: int = 100,
        router: CrossBCEventRouter | None = None,
        session_factory: Callable[[], Any] | None = None,
    ) -> None:
        self._outbox = outbox_repository
        self._publisher = publisher
        self._batch_size = batch_size
        self._router = router
        self._session_factory = session_factory

    def process_batch(
        self,
        tenant_id: str,
        exclude_event_types: frozenset[str] = frozenset(),
    ) -> int:
        """Process a batch of pending entries. Returns number published.

        ``exclude_event_types`` keeps deferred event types pending (e.g. the
        S6 ``PaymentRecorded`` path) instead of publishing them without their
        authorized consumer. The caller owns the commit.
        """
        entries = self._pending_entries(tenant_id, exclude_event_types)
        published_count = 0

        for entry in entries:
            try:
                if self._router is not None and self._router.has_consumer(
                    entry.event_type,
                ):
                    # I-002: cross-BC delivery via router.
                    # Router opens its own session for the consumer.
                    assert self._session_factory is not None
                    self._router.route(entry, self._session_factory)
                else:
                    # Legacy: publish via EventPublisher.
                    self._publish_entry(entry)
                self._outbox.mark_published(entry.id)
                published_count += 1
            except Exception as e:
                logger.error(
                    "Failed to publish outbox entry %s: %s", entry.id, str(e),
                )
                self._outbox.mark_failed(entry.id, str(e))

        return published_count

    def _pending_entries(
        self,
        tenant_id: str,
        exclude_event_types: frozenset[str],
    ) -> list[OutboxEntry]:
        """Return pending entries, keeping excluded types behind.

        Repositories implementing the domain interface filter at source. A
        duck-typed repository without ``get_pending_excluding`` falls back to
        an in-memory filter of one batch (legacy test doubles only — the
        production repository always filters in SQL).
        """
        getter = getattr(self._outbox, "get_pending_excluding", None)
        if callable(getter):
            return getter(
                tenant_id, exclude_event_types, limit=self._batch_size,
            )
        entries = self._outbox.get_pending(tenant_id, limit=self._batch_size)
        return [
            entry for entry in entries
            if entry.event_type not in exclude_event_types
        ]

    def _publish_entry(self, entry: OutboxEntry) -> None:
        """Reconstruct and publish a single outbox entry.

        The outbox entry carries the full payload for traceability.
        For publication, we reconstruct only the base DomainEvent fields
        since the consumer may not have the original event class available.
        The payload is passed as-is for consumers that need it.
        """
        from datetime import datetime

        occurred_at = entry.occurred_at
        if isinstance(occurred_at, str):
            occurred_at = datetime.fromisoformat(occurred_at)

        # Reconstruct only base DomainEvent fields
        event = DomainEvent(
            event_id=entry.event_id,
            aggregate_id=entry.aggregate_id,
            aggregate_type=entry.aggregate_type,
            occurred_at=occurred_at,
            event_version=entry.event_version,
            correlation_id=entry.correlation_id,
            causation_id=entry.causation_id,
        )
        self._publisher.publish(event)
