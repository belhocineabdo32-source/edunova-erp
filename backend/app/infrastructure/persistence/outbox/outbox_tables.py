"""Outbox and Inbox persistence tables — I-001 foundation.

Additive and non-destructive. Two new tables for cross-BC reliable
event infrastructure (TD-009: Transactional Outbox + Idempotent Consumer).

Conventions follow existing patterns:
- String(36) for IDs (UUID as string)
- DateTime(timezone=True) for timestamps
- Integer for versioning/counters
- MetaData per module (merged into Base.metadata via base.py)
- tenant_id for isolation
"""

from __future__ import annotations

from sqlalchemy import (
    Column,
    DateTime,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
)

metadata = MetaData()

# ---------------------------------------------------------------------------
# outbox_entries — transactional outbox for cross-BC event publication
# ---------------------------------------------------------------------------
# Invariant: committed atomically with business state in the producer BC.
# A processor polls PENDING entries, publishes, and marks PUBLISHED.
# If publish fails, entry is marked FAILED for retry visibility.
outbox_entries_table = Table(
    "outbox_entries",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    Column("event_type", String(255), nullable=False),
    Column("aggregate_id", String(36), nullable=False),
    Column("aggregate_type", String(255), nullable=False),
    Column("event_id", String(36), nullable=False, unique=True),
    Column("payload", Text, nullable=False),  # JSON-serialized event data
    Column("occurred_at", DateTime(timezone=True), nullable=False),
    Column("correlation_id", String(36), nullable=True),
    Column("causation_id", String(36), nullable=True),
    Column("event_version", Integer, nullable=False, default=1),
    Column(
        "status",
        String(20),
        nullable=False,
        default="PENDING",
    ),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("published_at", DateTime(timezone=True), nullable=True),
    Column("failure_reason", Text, nullable=True),
    Column("retry_count", Integer, nullable=False, default=0),
    # Indexes for processor polling and tenant isolation
    Index("ix_outbox_entries_status_created", "status", "created_at"),
    Index("ix_outbox_entries_tenant_id", "tenant_id"),
    Index("ix_outbox_entries_event_id", "event_id", unique=True),
)

# ---------------------------------------------------------------------------
# inbox_processed_facts — consumer idempotency tracking
# ---------------------------------------------------------------------------
# Invariant: (event_id, consumer_id) is unique per tenant.
# Duplicate delivery → silently ignored.
# Correction → new event_id → processed as new fact.
inbox_processed_facts_table = Table(
    "inbox_processed_facts",
    metadata,
    Column("event_id", String(36), nullable=False),
    Column("consumer_id", String(255), nullable=False),
    Column("tenant_id", String(36), nullable=False),
    Column("event_type", String(255), nullable=False),
    Column("processed_at", DateTime(timezone=True), nullable=False),
    # Composite PK for idempotency
    Index(
        "pk_inbox_processed_facts",
        "event_id",
        "consumer_id",
        unique=True,
    ),
    Index("ix_inbox_processed_facts_tenant_id", "tenant_id"),
)
