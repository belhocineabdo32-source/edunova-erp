"""BCMP-010 — additive Students modernization columns (ADR-037 §8).

Adds to ``students``:
  * ``tenant_id`` — STRING(36) NOT NULL, backfilled from ``school_id``
    (ADR-027 zero-translation mirror; BCMP-002/003/004/005/008/009
    precedent — legacy ``school_id`` IS the tenant)
  * ``version``   — INTEGER NOT NULL server_default '1' (ConcurrencyToken,
    ADR-028 P4)
  * tenant index  — repository tenant scoping (P3)
  * unique ``uq_students_school_id_student_code (school_id,
    student_code)`` — R-2 dual enforcement of ``student_code``
    per-school uniqueness (the legacy schema enforced it service-level
    only; a race -> 500)

No new tables, no new enums (``gender`` + ``studentstatus`` are the
legacy PG enums — untouched), no new FKs (the certified
enrollments/admission_requests/assessment_results student anchors
stay), no drops (ADR-037 §8: additive-only). Delete is rejected by
ADR-037 R-1 — deactivate-guards live in the repository layer (raw COUNT
over non-terminal enrollments + admission_requests + assessment_results
-> ConflictError -> 409; no DDL).

Downgrade drops exactly the additive unique + index + 2 columns.
"""

import sqlalchemy as sa
from alembic import op

revision = "e4f8a1b2c9d6"
down_revision = "d7a1b2c3e4f5"
branch_labels = None
depends_on = None

TABLE = "students"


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
    # ADR-037 R-2 — unique (school_id, student_code) per school. The
    # table holds 0 rows (live dev-PG), so the constraint applies
    # cleanly; duplicate codes remain a 409 at the application layer.
    # Batch mode: sqlite cannot ALTER ADD CONSTRAINT — alembic's
    # batch mode uses the copy-and-move strategy there while emitting
    # a native ALTER on PostgreSQL (BCMP-007 inline-constraint
    # precedent; shared sqlite chain test in test_identity_migration).
    with op.batch_alter_table(TABLE) as batch_op:
        batch_op.create_unique_constraint(
            "uq_students_school_id_student_code",
            ["school_id", "student_code"],
        )


def downgrade() -> None:
    with op.batch_alter_table(TABLE) as batch_op:
        batch_op.drop_constraint(
            "uq_students_school_id_student_code", type_="unique"
        )
    op.drop_index(f"ix_{TABLE}_tenant_id", table_name=TABLE)
    op.drop_column(TABLE, "tenant_id")
    op.drop_column(TABLE, "version")