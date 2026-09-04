"""ACT-04 — Admission Arabic name fields (Product Truth §3.3 / P-07).

Additive, reversible extension to the ratified ``admission_requests``
table, mirroring the Student BC precedent (d4e5f6a7b8c9): two
independent, NULLABLE Arabic identity columns on the applicant seed:
* ``first_name_ar`` — Arabic given name (الاسم بالعربية)
* ``last_name_ar``  — Arabic surname   (اللقب بالعربية)

Contract (act-critical):
* NOT derived/transliterated from the Latin names — Unicode capture only.
* Existing rows keep NULL (nullable — additive-only, ADR-028).
* No pipeline state, no command vocabulary, no guardian field: the
  ADR-033 freeze is untouched (guardian modelling is blocked by GOV-02).

Reversible: downgrade drops the two columns.
"""
from __future__ import annotations

from alembic import op
from sqlalchemy import Column, String

revision = "e5f6a7b8c9d0"
down_revision = "d4e5f6a7b8c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admission_requests",
        Column("first_name_ar", String(100), nullable=True),
    )
    op.add_column(
        "admission_requests",
        Column("last_name_ar", String(100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("admission_requests", "last_name_ar")
    op.drop_column("admission_requests", "first_name_ar")
