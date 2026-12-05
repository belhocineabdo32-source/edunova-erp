"""P2 — invoice lines and audited discount (GC-8, bounded).

Additive and non-destructive:

  * ``invoice_lines`` — one money component per invoice (BR-FIN-007).
    ``SUM(amount)`` per invoice equals ``invoices.amount``; every existing
    invoice is backfilled with a single aggregate ``TUITION`` line equal
    to its ``amount`` (D4). ``amount >= 0`` is a storage constraint.
  * ``invoicelinetype`` — a NEW PG enum with five labels; sqlite compiles
    it to VARCHAR (``create_type=False`` — BCMP-006/ACT-26 precedent).
  * ``financial_contracts.discount_reason VARCHAR(300) NULL`` and
    ``financial_contracts.discount_actor_id VARCHAR(36) NULL`` — the
    audited discount (D2). Legacy rows stay NULL: no actor is invented for
    history.

No change to ``invoices.amount`` / ``balance`` / ``status``; no row
rewrite. Downgrade drops exactly the table, the two columns and the enum.
"""

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import context, op

revision = "p2i1n2l3i4n5"
down_revision = "f1i2n3a4n5c6"
branch_labels = None
depends_on = None

CONTRACTS = "financial_contracts"
INVOICES = "invoices"
LINES = "invoice_lines"
ENUM_NAME = "invoicelinetype"


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def _line_type() -> sa.Enum:
    """The ``invoicelinetype`` type — five labels, no more (D3).

    ``create_type=False`` so ``create_table`` does not emit a second
    CREATE TYPE beside the explicit ``.create()`` below."""
    return sa.dialects.postgresql.ENUM(
        "TUITION",
        "REGISTRATION",
        "BOOKS",
        "MATERIALS",
        "ACTIVITIES",
        name=ENUM_NAME,
        create_type=False,
    )


def _backfill_lines() -> None:
    """D4 — one aggregate ``TUITION`` line per existing invoice."""
    bind = op.get_bind()
    rows = bind.execute(
        sa.text(
            f"SELECT id, tenant_id, amount, created_at FROM {INVOICES}"
        )
    ).fetchall()
    lines = sa.table(
        LINES,
        sa.column("id", sa.String),
        sa.column("tenant_id", sa.String),
        sa.column("invoice_id", sa.String),
        sa.column("line_type", _line_type() if _is_postgresql() else sa.String),
        sa.column("description", sa.String),
        sa.column("amount", sa.Numeric),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    for invoice_id, tenant_id, amount, created_at in rows:
        if not isinstance(created_at, datetime):
            # Raw SQL on sqlite returns the stored timestamp as text; the
            # line insert goes through a typed DateTime column.
            created_at = datetime.now(UTC)
        bind.execute(
            lines.insert().values(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                invoice_id=invoice_id,
                line_type="TUITION",
                description=None,
                amount=amount,
                created_at=created_at or datetime.now(UTC),
            )
        )


def upgrade() -> None:
    line_type = _line_type()
    if _is_postgresql():
        line_type.create(op.get_bind(), checkfirst=True)

    op.add_column(
        CONTRACTS,
        sa.Column("discount_reason", sa.String(length=300), nullable=True),
    )
    op.add_column(
        CONTRACTS,
        sa.Column("discount_actor_id", sa.String(length=36), nullable=True),
    )

    op.create_table(
        LINES,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("invoice_id", sa.String(length=36), nullable=False),
        sa.Column("line_type", line_type, nullable=False),
        sa.Column("description", sa.String(length=200), nullable=True),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["invoice_id"],
            [f"{INVOICES}.id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "amount >= 0", name="ck_invoice_line_amount_non_negative"
        ),
    )
    op.create_index(
        "ix_invoice_lines_tenant_id", LINES, ["tenant_id"], unique=False
    )
    op.create_index(
        "ix_invoice_lines_invoice_id", LINES, ["invoice_id"], unique=False
    )

    _backfill_lines()


def downgrade() -> None:
    op.drop_index("ix_invoice_lines_invoice_id", table_name=LINES)
    op.drop_index("ix_invoice_lines_tenant_id", table_name=LINES)
    op.drop_table(LINES)
    op.drop_column(CONTRACTS, "discount_actor_id")
    op.drop_column(CONTRACTS, "discount_reason")
    if _is_postgresql():
        _line_type().drop(op.get_bind(), checkfirst=True)
