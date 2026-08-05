"""BCMP-009 — additive Subjects modernization columns (ADR-036 §8).

Adds to ``subjects``:
  * ``tenant_id`` — STRING(36) NOT NULL, backfilled from ``school_id``
    (ADR-027 zero-translation mirror; BCMP-002/003/004/005/008
    precedent — legacy ``school_id`` IS the tenant)
  * ``version``   — INTEGER NOT NULL server_default '1' (ConcurrencyToken,
    ADR-028 P4)
  * tenant index  — repository tenant scoping (P3)

No new tables, no new enums (``subjects`` carries no enum — ``is_active``
is a plain boolean, ADR-036 §5), no new FKs (the legacy
enrollments/groups subject anchors stay), no unique changes, no drops
(ADR-036 §8: additive-only). Delete is rejected by ADR-036 R-1 —
deactivate-guards live in the repository layer (raw COUNT over
non-terminal enrollments + groups -> ConflictError -> 409; no DDL).

Downgrade drops exactly the additive index + 2 columns.
"""

import sqlalchemy as sa
from alembic import op

revision = "d7a1b2c3e4f5"
down_revision = "c9d4e5f6a7b8"
branch_labels = None
depends_on = None

TABLE = "subjects"


def upgrade() -> None:
    op.add_column(
        TABLE,
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
    )
    op.add_column(
        TABLE,
        sa.Column(
            "tenant_id",
            sa.String(length=36),
            nullable=False,
            server_default=sa.text("''"),
        ),
    )
    # Backfill from school_id (ADR-027: school_id IS tenant_id).
    op.execute(
        f"UPDATE {TABLE} SET tenant_id = school_id WHERE tenant_id = ''"
    )
    op.create_index(
        f"ix_{TABLE}_tenant_id", TABLE, ["tenant_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(f"ix_{TABLE}_tenant_id", table_name=TABLE)
    op.drop_column(TABLE, "tenant_id")
    op.drop_column(TABLE, "version")
