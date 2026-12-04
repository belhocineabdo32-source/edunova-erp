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
