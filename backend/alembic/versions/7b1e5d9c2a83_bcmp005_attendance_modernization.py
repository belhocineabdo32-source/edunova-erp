"""BCMP-005 — additive Attendance modernization columns (ADR-032 §8).

Adds to ``attendance_records`` and ``learning_sessions``:
  * ``version``   — INTEGER NOT NULL server_default '1'  (ConcurrencyToken, ADR-028 P4)
  * ``tenant_id`` — STRING(36) NOT NULL, backfilled from ``school_id`` (ADR-027
    zero-translation mirror; BCMP-002 ``d3e8b5f1a902`` / BCMP-003 ``1f2e9a40c5d1`` /
    BCMP-004 ``6c3e8f2a91b4`` precedent)
  * ``ix_attendance_records_tenant_id`` / ``ix_learning_sessions_tenant_id`` —
    repository tenant scoping (P3)

Backfill executes for pattern consistency — both tables hold 0 rows today
(BCMP-005 Discovery §2.5), so it is a no-op.

No new tables, no enum changes, no new FKs, no new unique indexes
(``uq_attendance_per_enrollment_session`` untouched), no drops
(ADR-032 §8: additive-only; island tables are NOT created — R-1).
Downgrade drops exactly the additive indexes + 4 columns (2 per table).
"""

import sqlalchemy as sa
from alembic import op

revision = "7b1e5d9c2a83"
down_revision = "6c3e8f2a91b4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("attendance_records", "learning_sessions"):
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
    for table in ("attendance_records", "learning_sessions"):
        op.drop_index(f"ix_{table}_tenant_id", table_name=table)
        op.drop_column(table, "tenant_id")
        op.drop_column(table, "version")
