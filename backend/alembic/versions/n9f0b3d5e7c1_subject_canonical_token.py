"""EDUNOVA Subject canonical token — add ``subjects.token`` (RATIFIED 2026-08-19).

Additive-only, non-destructive:

* adds the nullable ``subjects.token`` column (canonical Group-code Subject
  token, e.g. English -> ``EN``; NULL = unresolved — Group operational-code
  generation is rejected for such Subjects);
* backfills the three RATIFIED canonical tokens for existing Subjects
  (English -> EN, French -> FR, Arabic -> AR) matched by canonical subject
  name — no operational ``subject.code`` value is read, no other Subject
  mapping is invented, and no historical Group code is rewritten.

Safe on both PostgreSQL and the SQLite test environment. No Books, Finance,
or Attendance tables are touched.
"""

import sqlalchemy as sa

from alembic import op

revision = "n9f0b3d5e7c1"
down_revision = "m8d3e5f7a9b1"  # current head (identifier system)
branch_labels = None
depends_on = None

# RATIFIED canonical Subject tokens (governance 2026-08-19) — canonical and
# NOT tenant-configurable; these are the ONLY three mappings.
_CANONICAL_SUBJECT_TOKENS = (
    ("ENGLISH", "EN"),
    ("FRENCH", "FR"),
    ("ARABIC", "AR"),
)


def upgrade() -> None:
    op.add_column("subjects", sa.Column("token", sa.String(4), nullable=True))
    for upper_name, token in _CANONICAL_SUBJECT_TOKENS:
        op.execute(
            sa.text(
                "UPDATE subjects SET token = :token "
                "WHERE UPPER(TRIM(name)) = :name AND token IS NULL"
            ).bindparams(token=token, name=upper_name)
        )


def downgrade() -> None:
    op.drop_column("subjects", "token")
