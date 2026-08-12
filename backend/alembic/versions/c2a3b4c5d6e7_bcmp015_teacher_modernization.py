"""BCMP-015 — additive Teacher modernization columns (ADR-041 §8).

Adds to ``teachers``:
  * ``tenant_id`` — VARCHAR(36) NOT NULL server_default '' then
    backfilled deterministically from the legacy anchor join
    ``users.school_id WHERE teachers.user_id = users.id`` (ADR-027
    tenant-by-construction; the legacy table has NO ``school_id``
    column — the additive carrier IS the tenant, ADR-041 §8/RT-4)
  * ``version`` — INTEGER NOT NULL server_default '1'
    (ConcurrencyToken, ADR-028 P4)
  * ``is_active`` — BOOLEAN NOT NULL server_default 'true' then
    backfilled from ``users.is_active`` (the legacy mirror; after
    modernization ``teachers.is_active`` is the AUTHORITATIVE
    reporting source — RT-6)
  * profile carrier columns (RT-4: Teacher BC owns the business/
    profile representation) — ``first_name`` / ``last_name`` /
    ``email`` / ``phone`` backfilled from the anchor join (the
    legacy table has no profile columns at all; the ``users`` anchor
    row is the only legacy source of truth for every profile field)
  * ``ix_teachers_tenant_id`` — non-unique tenant index (repository
    tenant scoping, P3)

No unique constraint is added — ``ix_teachers_employee_code`` /
``ix_teachers_user_id`` (unique) ALREADY EXIST in the live schema
(E-1; dual enforcement — the DB half pre-solved). ``email`` is NOT
unique here: uniqueness stays Identity's authority (RT-6). No tables,
no enums, no FKs, no drops, no renames, no new status machinery
(ADR-041 §13 — RT-8), no BCMP-013 (Scheduling stays NOT AUTHORIZED).

The backfill is deterministic: every legacy row's ``user_id`` FK
resolves through ``users`` (NOT NULL FK + sentinel-anchored rows), so
``tenant_id``/``email``/``first_name``/``last_name``/``is_active``
converge from the join. ``phone`` has no legacy source and stays NULL
(no invented value). Dev DB holds 0 teacher rows — the backfill is a
no-op there, asserted in the PG roundtrip (seeded legacy 9-column row
survives downgrade, re-backfilled on re-upgrade).

Native ``op.add_column`` (no constraint added -> plain batch-
compatible — the shared sqlite migration chain stays green; ADR-010
§8 / ADR-011R INFO-1 parity).
"""

import sqlalchemy as sa
from alembic import op

revision = "c2a3b4c5d6e7"
down_revision = "b14c2d3e4f5a"
branch_labels = None
depends_on = None

TABLE = "teachers"


def upgrade() -> None:
    op.add_column(
        TABLE,
        sa.Column(
            "tenant_id",
            sa.String(length=36),
            nullable=False,
            server_default=sa.text("''"),
        ),
    )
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
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.add_column(
        TABLE,
        sa.Column(
            "first_name",
            sa.String(length=100),
            nullable=False,
            server_default=sa.text("''"),
        ),
    )
    op.add_column(
        TABLE,
        sa.Column(
            "last_name",
            sa.String(length=100),
            nullable=False,
            server_default=sa.text("''"),
        ),
    )
    op.add_column(
        TABLE,
        sa.Column(
            "email",
            sa.String(length=255),
            nullable=False,
            server_default=sa.text("''"),
        ),
    )
    op.add_column(
        TABLE,
        sa.Column(
            "phone",
            sa.String(length=20),
            nullable=True,
        ),
    )
    # Deterministic backfill from the legacy anchor join
    # (users.school_id IS the tenant; users rows are sentinel-anchored,
    # NOT NULL FK — every teacher row resolves).
    op.execute(
        f"UPDATE {TABLE} SET tenant_id = u.school_id, "
        f"first_name = u.first_name, last_name = u.last_name, "
        f"email = u.email, phone = u.phone, is_active = u.is_active "
        f"FROM users u WHERE {TABLE}.user_id = u.id "
        f"AND {TABLE}.tenant_id = ''"
    )
    op.create_index(
        f"ix_{TABLE}_tenant_id", TABLE, ["tenant_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(f"ix_{TABLE}_tenant_id", table_name=TABLE)
    op.drop_column(TABLE, "tenant_id")
    op.drop_column(TABLE, "version")
    op.drop_column(TABLE, "is_active")
    op.drop_column(TABLE, "first_name")
    op.drop_column(TABLE, "last_name")
    op.drop_column(TABLE, "email")
    op.drop_column(TABLE, "phone")
