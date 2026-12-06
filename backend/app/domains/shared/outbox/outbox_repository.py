"""OutboxEntry repository interface — I-001 foundation.

Domain-level abstraction for outbox persistence.
Infrastructure implementations belong in the Infrastructure layer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.outbox.outbox_entry import OutboxEntry


class OutboxEntryRepository(ABC):
    """Repository for outbox entries — append, query pending, mark published/failed.

    Commit-free: the UnitOfWork owns transaction boundaries.
    Tenant-scoped: all queries are tenant-filtered.
    """

    @abstractmethod
    def add(self, entry: OutboxEntry) -> None:
        """Persist an outbox entry within the current transaction."""
        ...

    @abstractmethod
    def get_pending(self, tenant_id: str, limit: int = 100) -> list[OutboxEntry]:
        """Return unpublished entries for a tenant, ordered by created_at."""
        ...

    def get_pending_excluding(
        self,
        tenant_id: str,
        excluded_event_types: frozenset[str],
        limit: int = 100,
    ) -> list[OutboxEntry]:
        """Return pending entries whose type is not excluded.

        Used by the operational drain to keep deferred event types (the S6
        entitlement path) PENDING instead of publishing them without their
        authorized consumer. Implementations with a native query should
        override this; the default filters a bounded scan of
        ``get_pending`` so simple/in-memory repositories keep working.
        """
        if not excluded_event_types:
            return self.get_pending(tenant_id, limit=limit)

        window = max(limit * 10, 1000)
        for _ in range(8):
            page = self.get_pending(tenant_id, limit=window)
            filtered = [
                entry
                for entry in page
                if entry.event_type not in excluded_event_types
            ]
            if filtered or len(page) < window:
                return filtered[:limit]
            window *= 4
        return []

    @abstractmethod
    def mark_published(self, entry_id: str) -> None:
        """Mark an entry as published."""
        ...

    @abstractmethod
    def mark_failed(self, entry_id: str, reason: str) -> None:
        """Mark an entry as failed with a reason."""
        ...

    @abstractmethod
    def count_pending(self, tenant_id: str) -> int:
        """Count unpublished entries for a tenant."""
        ...
