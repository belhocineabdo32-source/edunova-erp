"""ADR-048 — Finance monthly billing cadence (`GC-1 = B`).

Additive and non-destructive:

  * ``financial_contracts.monthly_amount NUMERIC(12,2) NULL`` — the
    explicit monthly fee (Q7). Legacy rows stay NULL and are never billed
    monthly (Q8 — no retroactive billing).
  * ``invoices.period_start DATE NULL`` / ``invoices.period_end DATE NULL``
    — the billing period. Legacy one-shot rows stay NULL.
  * ``uq_invoice_period_per_contract`` — a PARTIAL unique index on
    ``(contract_id, period_start) WHERE period_start IS NOT NULL``. It is
    the database-level idempotency rule for ``IssuePeriodInvoices``; the
    legacy NULL periods are excluded, so existing rows are untouched.

No enum change, no backfill, no row rewrite, no dropped column.
Downgrade drops exactly the index and the three columns.
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "f1i2n3a4n5c6"
down_revision = "x1y2z3a4b5c6"
branch_labels = None
depends_on = None

CONTRACTS = "financial_contracts"
INVOICES = "invoices"
INDEX = "uq_invoice_period_per_contract"


def upgrade() -> None:
    op.add_column(
        CONTRACTS,
        sa.Column("monthly_amount", sa.Numeric(12, 2), nullable=True),
    )
    op.add_column(
        INVOICES,
        sa.Column("period_start", sa.Date(), nullable=True),
    )
    op.add_column(
        INVOICES,
        sa.Column("period_end", sa.Date(), nullable=True),
    )
    op.create_index(
        INDEX,
        INVOICES,
        ["contract_id", "period_start"],
        unique=True,
        postgresql_where=sa.text("period_start IS NOT NULL"),
        sqlite_where=sa.text("period_start IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(INDEX, table_name=INVOICES)
    op.drop_column(INVOICES, "period_end")
    op.drop_column(INVOICES, "period_start")
    op.drop_column(CONTRACTS, "monthly_amount")
