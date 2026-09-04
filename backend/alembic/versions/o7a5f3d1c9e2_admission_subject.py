"""EDUNOVA Registration UX-01 D1 — add ``admission_requests.subject_id``
(RATIFIED 2026-08-19).

Additive-only, non-destructive:

* adds the nullable ``admission_requests.subject_id`` (reference identity to
  ``subjects.id`` — D1), with a PG-only FK mirroring the existing admission
  reference columns (SQLite test runner cannot ALTER ADD CONSTRAINT);
* **NO backfill** — historical Admission Requests are preserved without an
  invented Subject (``subject_id`` stays NULL for them).

Safe on PostgreSQL and the SQLite test environment. No Student, Enrollment,
Group, or Subject row is rewritten.
"""

import sqlalchemy as sa
from alembic import op

revision = "o7a5f3d1c9e2"
down_revision = "n9f0b3d5e7c1"  # current head (Subject canonical token)
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admission_requests",
        sa.Column("subject_id", sa.String(36), nullable=True),
    )
    op.create_index(
        "ix_admission_requests_subject_id",
        "admission_requests",
        ["subject_id"],
        unique=False,
    )
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.create_foreign_key(
            "fk_admission_requests_subject_id",
            "admission_requests",
            "subjects",
            ["subject_id"],
            ["id"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.drop_constraint(
            "fk_admission_requests_subject_id",
            "admission_requests",
            type_="foreignkey",
        )
    op.drop_index(
        "ix_admission_requests_subject_id",
        table_name="admission_requests",
    )
    op.drop_column("admission_requests", "subject_id")
