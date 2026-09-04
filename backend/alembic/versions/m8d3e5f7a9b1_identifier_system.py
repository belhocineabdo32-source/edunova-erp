"""EDUNOVA Identifier System — RATIFIED additive schema.

Implements the ratified identifier design
(`governance/EDUNOVA_EDUCATIONAL_SEGMENT_AND_IDENTIFIER_SEQUENCE_TECHNICAL_DESIGN.md`,
ratified 2026-08-18):

* ``identifier_sequences`` — atomic per-(tenant, kind, year, scope)
  counters (concurrency-safe allocation via
  ``INSERT … ON CONFLICT DO UPDATE … RETURNING``).
* ``students.legacy_source_code`` — historical/source-system student
  identifier kept separate from the canonical generated ``STU-…`` code.
* ``groups.segment`` — RATIFIED canonical Educational Segment
  (``K``/``T``/``S``/``GA``) authoritative for group-code generation.
* ``groups.legacy_source_code`` — historical/source-system group code
  (e.g. ``En-en2/2``) preserved separately from the canonical
  ``EN-K-L2-G02``.
* ``enrollments.enrollment_number`` — RATIFIED ``ENR-YYYY-NNNNNN``
  (nullable for historical rows; unique per school).

Additive-only, non-destructive: existing rows are preserved and no
historical identifier is rewritten. No Books and no Finance tables are
touched.
"""

import sqlalchemy as sa
from alembic import op

revision = "m8d3e5f7a9b1"
down_revision = "l6a1b2c3d8e9"  # current head (ADR-044 Phase 2 Books)
branch_labels = None
depends_on = None


def _create_identifier_sequences() -> None:
    op.create_table(
        "identifier_sequences",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("sequence_kind", sa.String(20), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("scope_key", sa.String(120), nullable=False, server_default=""),
        sa.Column("current_value", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "sequence_kind",
            "year",
            "scope_key",
            name="uq_identifier_sequences_scope",
        ),
    )
    op.create_index(
        "ix_identifier_sequences_tenant_kind_year",
        "identifier_sequences",
        ["tenant_id", "sequence_kind", "year"],
    )


def upgrade() -> None:
    _create_identifier_sequences()

    op.add_column(
        "students",
        sa.Column("legacy_source_code", sa.String(50), nullable=True),
    )

    op.add_column("groups", sa.Column("segment", sa.String(2), nullable=True))
    op.add_column(
        "groups",
        sa.Column("legacy_source_code", sa.String(50), nullable=True),
    )

    op.add_column(
        "enrollments",
        sa.Column("enrollment_number", sa.String(25), nullable=True),
    )
    # Batch mode — SQLite cannot ALTER an existing table to add a UNIQUE
    # constraint; batch copies-and-rebuilds (SQLite) and is a plain ADD on
    # PostgreSQL, preserving identical semantics on both dialects.
    with op.batch_alter_table("enrollments") as batch:
        batch.create_unique_constraint(
            "uq_enrollments_school_id_enrollment_number",
            ["school_id", "enrollment_number"],
        )


def downgrade() -> None:
    with op.batch_alter_table("enrollments") as batch:
        batch.drop_constraint(
            "uq_enrollments_school_id_enrollment_number", type_="unique"
        )
    op.drop_column("enrollments", "enrollment_number")

    op.drop_column("groups", "legacy_source_code")
    op.drop_column("groups", "segment")

    op.drop_column("students", "legacy_source_code")

    op.drop_index(
        "ix_identifier_sequences_tenant_kind_year",
        table_name="identifier_sequences",
    )
    op.drop_table("identifier_sequences")
