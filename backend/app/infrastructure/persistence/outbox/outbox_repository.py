"""SqlAlchemy OutboxEntryRepository — I-001 foundation.

Persists outbox entries within the producer BC transaction.
The repository is commit-free; the UnitOfWork owns the transaction.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.domains.shared.outbox.outbox_entry import OutboxEntry, OutboxEntryStatus
from app.domains.shared.outbox.outbox_repository import OutboxEntryRepository
from app.infrastructure.persistence.outbox.outbox_tables import outbox_entries_table


class SqlAlchemyOutboxEntryRepository(OutboxEntryRepository):
    """SQLAlchemy implementation of the OutboxEntryRepository.

    tenant-scoped: all queries filter by tenant_id.
    commit-free: writes go to the session; UoW commits.
    """

    def __init__(self, session: Session, tenant_id: str) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, entry: OutboxEntry) -> None:
        self._session.execute(
            outbox_entries_table.insert().values(
                id=entry.id,
                tenant_id=entry.tenant_id,
                event_type=entry.event_type,
                aggregate_id=entry.aggregate_id,
                aggregate_type=entry.aggregate_type,
                event_id=entry.event_id,
                payload=json.dumps(entry.payload, default=str),
                occurred_at=entry.occurred_at,
                correlation_id=entry.correlation_id,
                causation_id=entry.causation_id,
                event_version=entry.event_version,
                status=entry.status.value,
                created_at=entry.created_at,
                published_at=entry.published_at,
                failure_reason=entry.failure_reason,
                retry_count=entry.retry_count,
            )
        )

    def get_pending(self, tenant_id: str, limit: int = 100) -> list[OutboxEntry]:
        rows = (
            self._session.execute(
                outbox_entries_table.select()
                .where(
                    outbox_entries_table.c.tenant_id == tenant_id,
                    outbox_entries_table.c.status == OutboxEntryStatus.PENDING.value,
                )
                .order_by(outbox_entries_table.c.created_at.asc())
                .limit(limit)
            )
            .mappings()
            .all()
        )
        return [self._row_to_entry(row) for row in rows]

    def get_pending_excluding(
        self,
        tenant_id: str,
        excluded_event_types: frozenset[str],
        limit: int = 100,
    ) -> list[OutboxEntry]:
        if not excluded_event_types:
            return self.get_pending(tenant_id, limit=limit)

        rows = (
            self._session.execute(
                outbox_entries_table.select()
                .where(
                    outbox_entries_table.c.tenant_id == tenant_id,
                    outbox_entries_table.c.status
                    == OutboxEntryStatus.PENDING.value,
                    outbox_entries_table.c.event_type.not_in(
                        sorted(excluded_event_types)
                    ),
                )
                .order_by(outbox_entries_table.c.created_at.asc())
                .limit(limit)
            )
            .mappings()
            .all()
        )
        return [self._row_to_entry(row) for row in rows]

    def mark_published(self, entry_id: str) -> None:
        self._session.execute(
            update(outbox_entries_table)
            .where(outbox_entries_table.c.id == entry_id)
            .values(
                status=OutboxEntryStatus.PUBLISHED.value,
                published_at=datetime.now(timezone.utc),
            )
        )

    def mark_failed(self, entry_id: str, reason: str) -> None:
        self._session.execute(
            update(outbox_entries_table)
            .where(outbox_entries_table.c.id == entry_id)
            .values(
                status=OutboxEntryStatus.FAILED.value,
                failure_reason=reason,
                retry_count=outbox_entries_table.c.retry_count + 1,
            )
        )

    def count_pending(self, tenant_id: str) -> int:
        from sqlalchemy import func, select

        result = self._session.execute(
            select(func.count())
            .select_from(outbox_entries_table)
            .where(
                outbox_entries_table.c.tenant_id == tenant_id,
                outbox_entries_table.c.status == OutboxEntryStatus.PENDING.value,
            )
        )
        return result.scalar() or 0

    def _row_to_entry(self, row: dict) -> OutboxEntry:
        return OutboxEntry(
            id=row["id"],
            tenant_id=row["tenant_id"],
            event_type=row["event_type"],
            aggregate_id=row["aggregate_id"],
            aggregate_type=row["aggregate_type"],
            event_id=row["event_id"],
            payload=json.loads(row["payload"]),
            occurred_at=row["occurred_at"],
            correlation_id=row["correlation_id"],
            causation_id=row["causation_id"],
            event_version=row["event_version"],
            status=OutboxEntryStatus(row["status"]),
            created_at=row["created_at"],
            published_at=row["published_at"],
            failure_reason=row["failure_reason"],
            retry_count=row["retry_count"],
        )
