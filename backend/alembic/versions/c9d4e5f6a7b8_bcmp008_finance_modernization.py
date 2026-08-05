"""BCMP-008 — additive Finance modernization columns (ADR-035 §8).

Adds to ``financial_contracts``, ``invoices`` and ``payments``:
  * ``tenant_id`` — STRING(36) NOT NULL, backfilled from ``school_id``
    (ADR-027 zero-translation mirror; BCMP-002/003/004/005 precedent —
    legacy ``school_id`` IS the tenant)
  * ``version``   — INTEGER NOT NULL server_default '1' (ConcurrencyToken,
    ADR-028 P4)
  * tenant indexes — repository tenant scoping (P3)

No new tables, no new enums (``contractstatus``/``invoicestatus``/
``paymentmethod`` already exist in PG — created by the initial schema),
no new FKs (the legacy FK chain contracts->invoices->payments +
enrollment/school anchors stays), no unique changes, no drops (ADR-035
§8: additive-only; no fictional tables — the island's 7 tables are never
created).

Delete guards live in the repository layer (raw COUNT over payments for a
contract's invoices -> ConflictError -> 409 — ADR-035 §5/§9; no DDL).

Downgrade drops exactly the additive indexes + 3 columns per table.
"""

import sqlalchemy as sa
from alembic import op

revision = "c9d4e5f6a7b8"
down_revision = "b5f9d3e7c1a2"
branch_labels = None
depends_on = None

TABLES = ("financial_contracts", "invoices", "payments")


def upgrade() -> None:
    for table in TABLES:
        op.add_column(
            table,
            sa.Column(
                "version",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("1"),
            ),
        )
        op.add_column(
            table,
            sa.Column(
                "tenant_id",
                sa.String(length=36),
                nullable=False,
                server_default=sa.text("''"),
            ),
        )
        # Backfill from school_id (ADR-027: school_id IS tenant_id).
        op.execute(
            f"UPDATE {table} SET tenant_id = school_id WHERE tenant_id = ''"
        )
        op.create_index(
            f"ix_{table}_tenant_id", table, ["tenant_id"], unique=False
        )


def downgrade() -> None:
    for table in TABLES:
        op.drop_index(f"ix_{table}_tenant_id", table_name=table)
        op.drop_column(table, "tenant_id")
        op.drop_column(table, "version")
