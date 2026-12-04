"""InboxProcessedFact repository interface — I-001 foundation.

Domain-level abstraction for consumer idempotency persistence.
Infrastructure implementations belong in the Infrastructure layer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.outbox.inbox_processed_fact import InboxProcessedFact


class InboxProcessedFactRepository(ABC):
    """Repository for processed fact records — idempotent consumer support.

    Commit-free: the UnitOfWork owns transaction boundaries.
    Tenant-scoped: all operations are tenant-filtered.
    """

    @abstractmethod
    def is_processed(self, event_id: str, consumer_id: str, tenant_id: str) -> bool:
        """Check if a specific event has been processed by a specific consumer."""
        ...

    @abstractmethod
    def record_processed(self, fact: InboxProcessedFact) -> None:
        """Record that an event has been processed by a consumer.

        Must be called within the same transaction as the business consequence
        to ensure atomicity.
        """
        ...

    @abstractmethod
    def mark_reprocessed(self, event_id: str, consumer_id: str, tenant_id: str) -> None:
        """Mark a previously processed fact as reprocessed (for corrections).

        A correction carries a NEW event_id, so this is rarely needed.
        This exists only for explicit correction reconciliation.
        """
        ...
