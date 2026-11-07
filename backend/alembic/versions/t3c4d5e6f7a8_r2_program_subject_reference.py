"""R-2.2 — ``programs.subject_id``: the authoritative Subject → Program
reference.

Additive and non-destructive (ADR-028). Delivers the relationship Product Truth
V3 §8.1 records as DECIDED — ``Subject → Program → Curriculum → Level`` — which
PA-01 P1-2 found was never implemented: no column, no DTO field, no API field,
and two frontend screens substituting a hardcoded ``name`` → Subject map.

WHAT THIS REVISION DOES
  1. ``ALTER TABLE programs ADD COLUMN subject_id VARCHAR(36) NULL``
  2. ``ix_programs_subject_id`` (non-unique — a Subject has many Programs)
  3. PG-only FK ``fk_programs_subject_id`` → ``subjects.id``, default NO ACTION,
     mirroring the ADR-036 R-4 reference-anchor contract already used by
     ``enrollments.subject_id``, ``groups.subject_id`` and
     ``admission_requests.subject_id``. Skipped on SQLite, which cannot
     ALTER ADD CONSTRAINT (precedent: ``o7a5f3d1c9e2``).

NULLABLE IS THE PRESERVATION PROPERTY. This revision is schema-only and writes
no row. Every existing Program row keeps its id, code, name and every other
column, and its ``subject_id`` starts out NULL. No Program is created, deleted,
renamed or re-coded, no historical data is mutated, and no
``updated_at``/``updated_by``/``version`` is touched. Populating ``subject_id``
is left entirely to the application.

Downgrade drops the FK, the index and the column, so it is complete and
reversible.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "t3c4d5e6f7a8"
down_revision = "b8c9d0e1f2a3"
branch_labels = None
depends_on = None

_TABLE = "programs"
_COLUMN = "subject_id"
_INDEX = "ix_programs_subject_id"
_FK = "fk_programs_subject_id"


def upgrade() -> None:
    """Add the column, index it, and FK it on PG. Writes no row."""
    op.add_column(
        _TABLE,
        sa.Column(_COLUMN, sa.String(36), nullable=True),
    )
    op.create_index(_INDEX, _TABLE, [_COLUMN], unique=False)

    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        # NO ACTION (the default): deleting a referenced Subject is refused by
        # the database, never cascaded into Program. ADR-036 R-4 anchor contract.
        op.create_foreign_key(
            _FK, _TABLE, "subjects", [_COLUMN], ["id"],
        )


def downgrade() -> None:
    """Drop what was created. Nothing else was written, so nothing else is
    undone — in particular no Program row is restored, because none was
    changed apart from the column being dropped here."""
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.drop_constraint(_FK, _TABLE, type_="foreignkey")
    op.drop_index(_INDEX, table_name=_TABLE)
    op.drop_column(_TABLE, _COLUMN)
