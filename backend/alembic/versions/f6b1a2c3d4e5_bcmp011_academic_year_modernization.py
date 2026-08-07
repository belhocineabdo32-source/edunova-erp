"""BCMP-011 — additive Academic Years modernization columns (ADR-038 §8).

Adds to ``academic_years``:
  * ``tenant_id`` — STRING(36) NOT NULL, backfilled from ``school_id``
    (ADR-027 zero-translation mirror; BCMP-002…010 precedent — legacy
    ``school_id`` IS the tenant)
  * ``version``   — INTEGER NOT NULL server_default '1' (ConcurrencyToken,
    ADR-028 P4)
  * tenant index  — repository tenant scoping (P3)

No new tables, no new enums (``academicyearstatus`` is the legacy PG
enum — untouched), no new FKs (the legacy classes anchor stays), NO
new unique constraint — ``uq_school_academic_year (school_id, name)``
PRE-EXISTS in the initial schema (ADR-038 R-2: the DB-unique half of
dual enforcement is already live), no drops (ADR-038 §8: additive-
only). Delete is rejected by ADR-038 R-1 — the close-guard lives in
the repository layer (raw COUNT over the legacy ``classes`` consumer
-> ConflictError -> 409; no DDL).

Downgrade drops exactly the additive index + 2 columns.
"""

import sqlalchemy as sa
from alembic import op

revision = "f6b1a2c3d4e5"
down_revision = "e4f8a1b2c9d6"
branch_labels = None
depends_on = None

TABLE = "academic_years"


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