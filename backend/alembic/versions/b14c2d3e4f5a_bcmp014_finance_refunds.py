"""BCMP-014 — Finance v1.1 Refunds AR extension (ADR-040 §15/§16).

Creates the single additive ``refunds`` table — the money-out fact of
the certified Accounts Receivable BC (ADR-035/ADR-040 Option A):

  * ``id``                 — VARCHAR(36) PK (aggregate identifier)
  * ``tenant_id``          — VARCHAR(36) NOT NULL (ADR-027 tenant-by-
    construction; no legacy ``school_id`` mirror — refunds has no
    legacy table to mirror, ADR-040 §7)
  * ``contract_id``        — reference-only FK -> financial_contracts
  * ``invoice_id``         — reference-only FK -> invoices
  * ``payment_id``         — optional reference-only FK -> payments
  * ``amount``             — Numeric(12,2) NOT NULL (RT-1 cap enforced
    at the application layer)
  * ``reason``             — VARCHAR(500) NOT NULL (RT-3 required free
    text; audit-integrity under A-9)
  * ``status``             — VARCHAR(20) NOT NULL server_default
    'RECORDED' (single ratified token; NO enum — ADR-040 §15: status
    token deferred to implementation review; no status machine)
  * ``return_method``      — VARCHAR(20) NULL (RT-4 data-only)
  * ``external_reference`` — VARCHAR(100) NULL (RT-4 data-only;
    Payment.reference parity)
  * ``idempotency_key``    — VARCHAR(64) NOT NULL
  * ``created_at``         — timestamptz NOT NULL server_default now()
  * ``version``            — INTEGER NOT NULL server_default '1'
    (ConcurrencyToken, ADR-028 P4; no mutation surface today — A-8
    holds vacuously, ADR-040 §7)
  * ``uq_refund_idempotency_per_tenant`` — UNIQUE (tenant_id,
    idempotency_key): ADR-040 §15 implementation-review resolution —
    idempotency for a money fact requires DB-level uniqueness so a
    concurrent duplicate submission can never double-refund (A-7);
    named per the certified ``uq_<scope>_<field>`` convention.
  * ``ix_refunds_tenant_id`` — non-unique tenant index (repository
    tenant scoping, P3).

Zero changes to the 3 certified tables (financial_contracts / invoices
/ payments) and to any other table; legacy data migration: NONE (new
table, 0 rows). Downgrade drops exactly the index + table; the PG
roundtrip proves the legacy finance schema survives untouched.

The shared sqlite chain stays green: ``op.create_table`` DDL (FK
constraints, unique constraint, server defaults) is natively
sqlite-compatible (initial-schema precedent ff5db1e83255).
"""

import sqlalchemy as sa
from alembic import op

revision = "b14c2d3e4f5a"
down_revision = "a98ef970128f"
branch_labels = None
depends_on = None

TABLE = "refunds"


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("contract_id", sa.String(length=36), nullable=False),
        sa.Column("invoice_id", sa.String(length=36), nullable=False),
        sa.Column("payment_id", sa.String(length=36), nullable=True),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'RECORDED'"),
        ),
        sa.Column("return_method", sa.String(length=20), nullable=True),
        sa.Column(
            "external_reference", sa.String(length=100), nullable=True
        ),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.ForeignKeyConstraint(
            ["contract_id"],
            ["financial_contracts.id"],
            name="fk_refunds_contract_id",
        ),
        sa.ForeignKeyConstraint(
            ["invoice_id"],
            ["invoices.id"],
            name="fk_refunds_invoice_id",
        ),
        sa.ForeignKeyConstraint(
            ["payment_id"],
            ["payments.id"],
            name="fk_refunds_payment_id",
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "idempotency_key",
            name="uq_refund_idempotency_per_tenant",
        ),
    )
    op.create_index(
        "ix_refunds_tenant_id", TABLE, ["tenant_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_refunds_tenant_id", table_name=TABLE)
    op.drop_table(TABLE)
