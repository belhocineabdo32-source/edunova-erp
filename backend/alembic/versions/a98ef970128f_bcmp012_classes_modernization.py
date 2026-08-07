"""BCMP-012 — additive Classes modernization columns (ADR-039 §8/§11).

Adds to ``classes``:
  * ``version``   — INTEGER NOT NULL server_default '1'
    (ConcurrencyToken, ADR-028 P4)
  * ``tenant_id`` — VARCHAR(36) NOT NULL server_default '' then
    backfilled from ``school_id`` (ADR-027 zero-translation mirror;
    BCMP-002/003/004/005/008/009/010/011 precedent — legacy ``school_id``
    IS the tenant)
  * ``ix_classes_tenant_id`` — non-unique tenant index (repository
    tenant scoping, P3)

No unique constraint is added — ``uq_class_code_per_school
(school_id, code)`` ALREADY EXISTS in the live schema (E-1; R-01 dual
enforcement — the DB half pre-solved). No tables, no enums, no FKs, no
drops, no renames (ADR-039 §11 — none). The `classes` table holds 0
rows today (E-10) — the backfill is a no-op, asserted in the PG
roundtrip.

Native ``op.add_column`` (no constraint added -> plain batch-
compatible — the shared sqlite migration chain stays green; ADR-010 §8 /
ADR-011R INFO-1 parity). Downgrade drops exactly the additive index +
2 columns; the roundtrip proves a seeded legacy 14-column row survives
(columns gone at downgrade, row intact, re-backfilled on re-upgrade).
"""

import sqlalchemy as sa
from alembic import op

revision = "a98ef970128f"
down_revision = "f6b1a2c3d4e5"
branch_labels = None
depends_on = None

TABLE = "classes"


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