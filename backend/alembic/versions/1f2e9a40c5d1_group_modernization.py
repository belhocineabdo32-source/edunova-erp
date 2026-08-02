"""BCMP-003 — additive Group modernization columns (ADR-030 §7).

Adds to ``groups``:
  * ``version``   — INTEGER NOT NULL server_default '1'  (ConcurrencyToken, ADR-028 P4)
  * ``tenant_id`` — STRING(36) NOT NULL, backfilled from ``school_id`` (ADR-027
    zero-translation mirror; BCMP-002 ``d3e8b5f1a902`` precedent)
  * ``ix_groups_tenant_id`` — repository tenant scoping (P3)

No new tables, no enum changes, no drops (ADR-030: additive-only, R-8).
Downgrade drops exactly the additive index + 2 columns (enum untouched).
"""

import sqlalchemy as sa
from alembic import op

revision = "1f2e9a40c5d1"
down_revision = "d3e8b5f1a902"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "groups",
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
    )
    op.add_column(
        "groups",
        sa.Column(
            "tenant_id",
            sa.String(length=36),
            nullable=False,
            server_default=sa.text("''"),
        ),
    )
    # Backfill from school_id (ADR-027: school_id IS tenant_id).
    op.execute("UPDATE groups SET tenant_id = school_id WHERE tenant_id = ''")
    op.create_index(
        "ix_groups_tenant_id", "groups", ["tenant_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_groups_tenant_id", table_name="groups")
    op.drop_column("groups", "tenant_id")
    op.drop_column("groups", "version")
