"""P0 Phase 2 — D2 optional academic depth.

Owner decision D2 authorizes flexible academic depth for Group, Enrollment and
Assessment:

    Subject -> Group
    Subject -> Program -> Group
    Subject -> Program -> Curriculum -> Group
    Subject -> Program -> Curriculum -> Level -> Group

This is the minimum schema relaxation required by that decision:

* ``groups.program_id`` / ``groups.level_id`` become NULLable.
* ``enrollments.program_id`` / ``enrollments.level_id`` become NULLable.
* ``assessments.program_id`` / ``assessments.level_id`` become NULLable.
* ``assessments.subject_id`` is added NULLable so a Subject-only assessment has
  a direct academic anchor. The existing ratified Assessment table carried only
  Program/Level/Group, so Subject-only support is otherwise not representable.

No row is rewritten, no Program/Curriculum/Level placeholder is created, and no
Subject reference is inferred or backfilled. Existing rows keep their current
values; existing assessments keep ``subject_id = NULL``.

Downgrade restores the prior NOT NULL constraints and removes the added
Assessment Subject anchor. It is deliberately conditional: PostgreSQL/SQLite
will refuse to restore NOT NULL while NULL academic-depth rows remain, so the
downgrade cannot silently destroy or invent data.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "d2a1b2c3d4e5"
down_revision = "u4d5e6f7a8b9"
branch_labels = None
depends_on = None

_ID = sa.String(length=36)

_OPTIONAL_COLUMNS = (
    ("groups", "program_id"),
    ("groups", "level_id"),
    ("enrollments", "program_id"),
    ("enrollments", "level_id"),
    ("assessments", "program_id"),
    ("assessments", "level_id"),
)


def _is_sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def _set_nullability(table: str, column: str, *, nullable: bool) -> None:
    if _is_sqlite():
        with op.batch_alter_table(table) as batch:
            batch.alter_column(
                column,
                existing_type=_ID,
                nullable=nullable,
            )
    else:
        op.alter_column(
            table,
            column,
            existing_type=_ID,
            existing_nullable=not nullable,
            nullable=nullable,
        )


def upgrade() -> None:
    op.add_column(
        "assessments",
        sa.Column("subject_id", _ID, nullable=True),
    )
    op.create_index(
        "ix_assessments_subject_id",
        "assessments",
        ["subject_id"],
        unique=False,
    )
    if not _is_sqlite():
        op.create_foreign_key(
            "fk_assessments_subject_id",
            "assessments",
            "subjects",
            ["subject_id"],
            ["id"],
        )

    for table, column in _OPTIONAL_COLUMNS:
        _set_nullability(table, column, nullable=True)


def downgrade() -> None:
    for table, column in reversed(_OPTIONAL_COLUMNS):
        _set_nullability(table, column, nullable=False)

    if not _is_sqlite():
        op.drop_constraint(
            "fk_assessments_subject_id",
            "assessments",
            type_="foreignkey",
        )
    op.drop_index("ix_assessments_subject_id", table_name="assessments")
    op.drop_column("assessments", "subject_id")
