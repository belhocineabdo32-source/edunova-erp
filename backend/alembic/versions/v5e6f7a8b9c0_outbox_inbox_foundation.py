"""I-001 — Transactional Outbox + Inbox foundation.

Additive and non-destructive. Two new infrastructure tables for
cross-BC reliable event infrastructure (TD-009):

  1. ``outbox_entries`` — transactional outbox for reliable event publication
  2. ``inbox_processed_facts`` — consumer idempotency tracking

Both tables are created empty. No existing table, column, type, constraint,
or row is touched.

WHY THIS REVISION EXISTS.

The current event lifecycle has a reliability gap:
    Business state committed → Event published → ?
If the process crashes after commit but before/during publication,
the event is permanently lost. This violates the approved invariant:
"Permanent divergence is prohibited."

The outbox pattern closes this gap:
    Business state + Outbox fact committed atomically
    → Separate processor publishes after commit
    → Failed publications remain recoverable

The inbox pattern provides consumer idempotency:
    Duplicate delivery → single business consequence
    Correction (new event_id) → processed as new fact

TES-002 precedent (nullable columns on existing table).
BCMP-008 precedent (additive infrastructure tables).
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers
revision = "v5e6f7a8b9c0"
down_revision = "d2a1b2c3d4e5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- outbox_entries ---
    op.create_table(
        "outbox_entries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("event_type", sa.String(255), nullable=False),
        sa.Column("aggregate_id", sa.String(36), nullable=False),
        sa.Column("aggregate_type", sa.String(255), nullable=False),
        sa.Column("event_id", sa.String(36), nullable=False),
        sa.Column("payload", sa.Text, nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("correlation_id", sa.String(36), nullable=True),
        sa.Column("causation_id", sa.String(36), nullable=True),
        sa.Column("event_version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failure_reason", sa.Text, nullable=True),
        sa.Column("retry_count", sa.Integer, nullable=False, server_default="0"),
    )
    op.create_index(
        "ix_outbox_entries_event_id",
        "outbox_entries",
        ["event_id"],
        unique=True,
    )
    op.create_index(
        "ix_outbox_entries_status_created",
        "outbox_entries",
        ["status", "created_at"],
    )
    op.create_index(
        "ix_outbox_entries_tenant_id",
        "outbox_entries",
        ["tenant_id"],
    )

    # --- inbox_processed_facts ---
    op.create_table(
        "inbox_processed_facts",
        sa.Column("event_id", sa.String(36), nullable=False),
        sa.Column("consumer_id", sa.String(255), nullable=False),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("event_type", sa.String(255), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "pk_inbox_processed_facts",
        "inbox_processed_facts",
        ["event_id", "consumer_id"],
        unique=True,
    )
    op.create_index(
        "ix_inbox_processed_facts_tenant_id",
        "inbox_processed_facts",
        ["tenant_id"],
    )


def downgrade() -> None:
    op.drop_table("inbox_processed_facts")
    op.drop_table("outbox_entries")
