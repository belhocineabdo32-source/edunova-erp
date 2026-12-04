"""SqlAlchemy InboxProcessedFactRepository — I-001 foundation.

Tracks which events a specific consumer has processed.
Supports idempotent consumer pattern: duplicate delivery → no duplicate consequence.

The repository is commit-free; the UnitOfWork owns the transaction.
Processing state and business consequence must be in the same transaction.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domains.shared.outbox.inbox_processed_fact import InboxProcessedFact
from app.domains.shared.outbox.inbox_repository import InboxProcessedFactRepository
from app.infrastructure.persistence.outbox.outbox_tables import (
    inbox_processed_facts_table,
)


class SqlAlchemyInboxProcessedFactRepository(InboxProcessedFactRepository):
    """SQLAlchemy implementation of the InboxProcessedFactRepository.

    tenant-scoped: all queries filter by tenant_id.
    commit-free: writes go to the session; UoW commits.
    """

    def __init__(self, session: Session, tenant_id: str) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def is_processed(self, event_id: str, consumer_id: str, tenant_id: str) -> bool:
        result = self._session.execute(
            select(func.count())
            .select_from(inbox_processed_facts_table)
            .where(
                inbox_processed_facts_table.c.event_id == event_id,
                inbox_processed_facts_table.c.consumer_id == consumer_id,
                inbox_processed_facts_table.c.tenant_id == tenant_id,
            )
        )
        return (result.scalar() or 0) > 0

    def record_processed(self, fact: InboxProcessedFact) -> None:
        self._session.execute(
            inbox_processed_facts_table.insert().values(
                event_id=fact.event_id,
                consumer_id=fact.consumer_id,
                tenant_id=fact.tenant_id,
                event_type=fact.event_type,
                processed_at=fact.processed_at,
            )
        )

    def mark_reprocessed(
        self, event_id: str, consumer_id: str, tenant_id: str
    ) -> None:
        # For corrections: a new event_id is processed as a new fact.
        # This method exists for explicit reconciliation but is rarely needed.
        self._session.execute(
            inbox_processed_facts_table.delete().where(
                inbox_processed_facts_table.c.event_id == event_id,
                inbox_processed_facts_table.c.consumer_id == consumer_id,
                inbox_processed_facts_table.c.tenant_id == tenant_id,
            )
        )
