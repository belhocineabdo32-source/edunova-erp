"""ACT-05 - Admission forward traceability: enrollment_id reference.

Additive, reversible extension to the ratified ``admission_requests``
table: one nullable ``enrollment_id`` column recording which enrollment a
converted request produced (Product Truth E-4 / OD-1 safe correction).

Contract (act-critical):
* Written ONLY by the existing POST /{id}/enroll confirmation intake
  (ADR-033 par.8) - Admission still never writes enrollment persistence
  (E-1); this is a reference to a row the Enrollment BC created.
* Nullable is mandatory: never-enrolled and historical rows have no value.
* FKs live in PostgreSQL by table convention - core table mirrors shape.

Reversible: downgrade drops the column.
"""
from __future__ import annotations

from alembic import op
from sqlalchemy import Column, String

revision = "f6a7b8c9d0e1"
down_revision = "e5f6a7b8c9d0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admission_requests",
        Column("enrollment_id", String(36), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("admission_requests", "enrollment_id")
