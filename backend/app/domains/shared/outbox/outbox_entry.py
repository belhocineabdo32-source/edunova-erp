"""OutboxEntry domain entity — transactional outbox foundation.

I-001 / TD-009: Business state + outbox fact committed atomically.
The entry is an immutable fact written inside the producer BC transaction.
A separate processor publishes entries after commit.

Invariant:
    BUSINESS STATE COMMITTED + OUTBOX FACT COMMITTED
    or
    BOTH ROLLED BACK

Never:
    BUSINESS STATE COMMITTED + FACT LOST
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


class OutboxEntryStatus(str, Enum):
    PENDING = "PENDING"
    PUBLISHED = "PUBLISHED"
    FAILED = "FAILED"


@dataclass(frozen=True, kw_only=True)
class OutboxEntry:
    """Immutable fact written atomically with business state.

    Follows the AggregateRoot pattern but is intentionally frozen —
    outbox entries are append-only facts, not mutable aggregates.
    Status transitions happen via dedicated methods returning new instances.
    """

    id: str = field(default_factory=lambda: str(uuid4()))
    tenant_id: str
    event_type: str
    aggregate_id: str
    aggregate_type: str
    event_id: str
    payload: dict[str, Any]
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    correlation_id: str | None = None
    causation_id: str | None = None
    event_version: int = 1
    status: OutboxEntryStatus = OutboxEntryStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    published_at: datetime | None = None
    failure_reason: str | None = None
    retry_count: int = 0

    def mark_published(self) -> OutboxEntry:
        """Return a new entry marked as published."""
        return OutboxEntry(
            id=self.id,
            tenant_id=self.tenant_id,
            event_type=self.event_type,
            aggregate_id=self.aggregate_id,
            aggregate_type=self.aggregate_type,
            event_id=self.event_id,
            payload=self.payload,
            occurred_at=self.occurred_at,
            correlation_id=self.correlation_id,
            causation_id=self.causation_id,
            event_version=self.event_version,
            status=OutboxEntryStatus.PUBLISHED,
            created_at=self.created_at,
            published_at=datetime.now(timezone.utc),
            failure_reason=None,
            retry_count=self.retry_count,
        )

    def mark_failed(self, reason: str) -> OutboxEntry:
        """Return a new entry marked as failed."""
        return OutboxEntry(
            id=self.id,
            tenant_id=self.tenant_id,
            event_type=self.event_type,
            aggregate_id=self.aggregate_id,
            aggregate_type=self.aggregate_type,
            event_id=self.event_id,
            payload=self.payload,
            occurred_at=self.occurred_at,
            correlation_id=self.correlation_id,
            causation_id=self.causation_id,
            event_version=self.event_version,
            status=OutboxEntryStatus.FAILED,
            created_at=self.created_at,
            published_at=None,
            failure_reason=reason,
            retry_count=self.retry_count + 1,
        )

    @classmethod
    def from_domain_event(cls, event: Any, tenant_id: str) -> OutboxEntry:
        """Create an outbox entry from a DomainEvent instance.

        Serializes the event to a dict payload using the event's to_dict()
        method plus any additional domain-specific fields.
        """
        from app.domains.shared.domain_event import DomainEvent

        if not isinstance(event, DomainEvent):
            raise TypeError(f"Expected DomainEvent, got {type(event)}")

        # Build payload from event's to_dict + all dataclass fields
        payload = event.to_dict()
        for field_name in vars(event):
            if field_name.startswith("_"):
                continue
            if field_name in payload:
                continue
            value = getattr(event, field_name)
            if hasattr(value, "isoformat"):
                value = value.isoformat()
            elif hasattr(value, "__str__") and not isinstance(value, (str, int, float, bool, type(None))):
                value = str(value)
            payload[field_name] = value

        return cls(
            tenant_id=tenant_id,
            event_type=type(event).__name__,
            aggregate_id=event.aggregate_id,
            aggregate_type=event.aggregate_type,
            event_id=str(event.event_id),
            payload=payload,
            occurred_at=event.occurred_at,
            correlation_id=str(event.correlation_id) if event.correlation_id else None,
            causation_id=str(event.causation_id) if event.causation_id else None,
            event_version=event.event_version,
        )
