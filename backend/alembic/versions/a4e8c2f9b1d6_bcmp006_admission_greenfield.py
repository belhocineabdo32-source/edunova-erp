"""BCMP-006 — Admission greenfield tables (ADR-033 §11).

Creates the production-aligned Admission persistence:
  * ``admissionstatus`` enum type — NEW / ENROLLED / CANCELLED (ratified
    minimal lifecycle, ADR-033 §7; new type — additive; no existing enum
    altered)
  * ``admission_requests`` — the ratified AdmissionRequest aggregate table
    (ADR-033 §5.2): tenant-by-construction ``tenant_id`` NOT NULL (ADR-027),
    applicant/guardian seed columns shaped to the production ``students``
    columns, ``program_id``/``level_id`` FK identity anchors (R-2 — NOT
    NULL, same-tenant-probed at the application layer), optional
    ``student_id`` (empty-safe), ``admissionstatus`` status, ConcurrencyToken
    ``version``, audit timestamps
  * ``admission_notes`` — supporting leaf (ADR-033 §5.3): content <= 2000,
    ambient ``created_by``, FK to the request (ON DELETE CASCADE mirrors the
    island contract; the DDD layer guards deletion itself)
  * approved indexes + FK constraints; delete guards live in the repository
    layer (raw COUNT over ``admission_notes`` -> ConflictError -> 409)

Explicitly NOT created (ADR-033 §11 — no invented persistence):
  * ``admission_contact_attempts`` — serves only the rejected contact
    pipeline (R-6); a table no command writes is dead persistence

No destructive change: no drops, no renames, no alterations of existing
tables; downgrade fully reverses (FKs, indexes, tables, type).
"""

import sqlalchemy as sa
from alembic import op

revision = "a4e8c2f9b1d6"
down_revision = "7b1e5d9c2a83"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # New enum type (ADR-033 §11). The type is created by the table DDL
    # itself (SQLAlchemy emits ``CREATE TYPE admissionstatus`` implicitly
    # when ``admission_requests`` is created on PostgreSQL — verified live:
    # an explicit ``op.execute(CREATE TYPE ...)`` + the implicit emission
    # collide with DuplicateObject). SQLite skips the type entirely (the
    # enum column compiles to VARCHAR via ``create_type=False`` — enables
    # the shared migration test on sqlite).
    bind = op.get_bind()
    is_postgres = bind.dialect.name != "sqlite"

    admission_status = sa.Enum(
        "NEW", "ENROLLED", "CANCELLED",
        name="admissionstatus",
        create_type=False,
    )

    op.create_table(
        "admission_requests",
        sa.Column("id", sa.String(length=36), primary_key=True),
        # ADR-027 tenant-by-construction (ADR-033 §6) — greenfield table
        # carries tenant_id only (no legacy reader needs a school_id alias).
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # Applicant seed — shaped to the production `students` columns
        # (ADR-033 §5.2; ADR-033 §4 — captured, never owned).
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=50), nullable=True),
        sa.Column("guardian_name", sa.String(length=150), nullable=True),
        sa.Column("guardian_phone", sa.String(length=50), nullable=True),
        # Reference identity (ADR-033 §9, R-2) — FK anchors to the
        # modernized Program/Level BCs; NOT NULL (no unanchored requests).
        sa.Column("program_id", sa.String(length=36), nullable=False),
        sa.Column("level_id", sa.String(length=36), nullable=False),
        # Optional existing-student link (empty-safe, capture-only).
        sa.Column("student_id", sa.String(length=36), nullable=True),
        # Ratified minimal lifecycle (ADR-033 §7).
        sa.Column(
            "status",
            admission_status,
            nullable=False,
            server_default=sa.text("'NEW'"),
        ),
        # ConcurrencyToken (ADR-028 P4).
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False,
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False,
        ),
    )

    op.create_table(
        "admission_notes",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # FK to the request — CASCADE mirrors the island contract ondelete;
        # the DDD repository guards deletion itself (ADR-033 §5.5).
        sa.Column(
            "admission_request_id",
            sa.String(length=36),
            nullable=False,
        ),
        sa.Column("content", sa.String(length=2000), nullable=False),
        # Ambient ICurrentUser identity (empty-safe; no actor column).
        sa.Column("created_by", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_index(
        "ix_admission_requests_tenant_id",
        "admission_requests",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_admission_notes_tenant_id", "admission_notes", ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_admission_notes_admission_request_id",
        "admission_notes",
        ["admission_request_id"],
        unique=False,
    )

    # FKs live on PostgreSQL (production schema); SQLite (test-only
    # runner — tests/infrastructure/identity migration test) cannot ALTER
    # ADD CONSTRAINT (BCMP-003/004/005 precedent: additive migrations add
    # no FK DDL).
    if is_postgres:
        op.create_foreign_key(
            "fk_admission_requests_program_id",
            "admission_requests",
            "programs",
            ["program_id"],
            ["id"],
        )
        op.create_foreign_key(
            "fk_admission_requests_level_id",
            "admission_requests",
            "levels",
            ["level_id"],
            ["id"],
        )
        op.create_foreign_key(
            "fk_admission_requests_student_id",
            "admission_requests",
            "students",
            ["student_id"],
            ["id"],
        )
        op.create_foreign_key(
            "fk_admission_notes_admission_request_id",
            "admission_notes",
            "admission_requests",
            ["admission_request_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.drop_constraint(
            "fk_admission_notes_admission_request_id",
            "admission_notes",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_admission_requests_student_id", "admission_requests",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_admission_requests_level_id", "admission_requests",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_admission_requests_program_id", "admission_requests",
            type_="foreignkey",
        )
    op.drop_index("ix_admission_notes_admission_request_id", table_name="admission_notes")
    op.drop_index("ix_admission_notes_tenant_id", table_name="admission_notes")
    op.drop_index("ix_admission_requests_tenant_id", table_name="admission_requests")
    op.drop_table("admission_notes")
    op.drop_table("admission_requests")
    if bind.dialect.name != "sqlite":
        op.execute("DROP TYPE admissionstatus")