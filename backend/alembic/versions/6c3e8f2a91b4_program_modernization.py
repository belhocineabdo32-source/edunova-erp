"""BCMP-004 — additive Program/Level modernization columns (ADR-031 §7).

Adds to ``programs`` and ``levels``:
  * ``version``   — INTEGER NOT NULL server_default '1'  (ConcurrencyToken, ADR-028 P4)
  * ``tenant_id`` — STRING(36) NOT NULL, backfilled from ``school_id`` (ADR-027
    zero-translation mirror; BCMP-002 ``d3e8b5f1a902`` / BCMP-003 ``1f2e9a40c5d1``
    precedent)
  * ``ix_programs_tenant_id`` / ``ix_levels_tenant_id`` — repository tenant
    scoping (P3)

No new tables, no enums, no new FKs, no new unique indexes, no drops
(ADR-031 §7: additive-only, R-8 — production `is_active` boolean stays the
only state; uniqueness stays per-school `uq_program_code_per_school` /
per-program `uq_level_code_per_program`).
Downgrade drops exactly the additive indexes + 4 columns (2 per table).
"""

import sqlalchemy as sa
from alembic import op

revision = "6c3e8f2a91b4"
down_revision = "1f2e9a40c5d1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("programs", "levels"):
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
    for table in ("programs", "levels"):
        op.drop_index(f"ix_{table}_tenant_id", table_name=table)
        op.drop_column(table, "tenant_id")
        op.drop_column(table, "version")
