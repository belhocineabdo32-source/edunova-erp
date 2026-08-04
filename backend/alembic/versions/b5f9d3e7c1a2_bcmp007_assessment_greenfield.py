"""BCMP-007 — Assessment greenfield tables (ADR-034 §11).

Creates the production-aligned Assessment persistence:
  * ``assessmentstatus`` enum type — SCHEDULED / IN_PROGRESS / COMPLETED /
    PUBLISHED (ratified minimal lifecycle, ADR-034 §7; new type — additive;
    no existing enum altered)
  * ``assessments`` — the ratified Assessment aggregate table (ADR-034
    §5.2): tenant-by-construction ``tenant_id`` NOT NULL (ADR-027),
    ``program_id``/``level_id`` FK identity anchors (R-2 — NOT NULL,
    same-tenant-probed at the application layer), optional ``group_id``
    (empty-safe — program/level-wide assessments), ``assessmentstatus``
    status, ``scheduled_date``, ConcurrencyToken ``version``, audit
    timestamps. NO ``assessment_type``/``unit_number`` (all 6 island types +
    the Unit concept rejected — ADR-034 §5.2/R-3).
  * ``assessment_results`` — per-student child (ADR-034 §5.3): ``student_id``
    FK identity anchor NOT NULL, ratified outcome fields (overall_score /
    overall_grade / pass_fail / teacher_comments), ``UNIQUE
    (assessment_id, student_id)`` — one result per student per assessment
    (island entity invariant). NO skill_results, NO teacher_recommendation
    (rejected machinery — ADR-034 §5.3/R-3).
  * ``assessment_notes`` — supporting leaf (ADR-034 §5.4): content <= 2000,
    ambient ``created_by``, FK to the assessment (ON DELETE CASCADE mirrors
    the island contract; the DDD layer guards deletion itself). NO
    ``category``/``author`` columns (rejected — ADR-034 §5.4).
  * approved indexes + FK constraints; delete guards live in the repository
    layer (raw COUNT over results/notes -> ConflictError -> 409)

Explicitly NOT created (ADR-034 §11 — no invented persistence):
  * ``skill_results`` — serves only the rejected skill machinery (R-3)
  * ``assessment_definition`` / ``assessment_recommendation`` /
    ``placement_*`` / ``retake_*`` tables — fabricated concepts (R-3)
  * ``assessment_type`` / ``unit_number`` columns — fabricated types (R-3)

No destructive change: no drops, no renames, no alterations of existing
tables; downgrade fully reverses (FKs, indexes, tables, type).
"""

import sqlalchemy as sa
from alembic import op

revision = "b5f9d3e7c1a2"
down_revision = "a4e8c2f9b1d6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # New enum type (ADR-034 §11). The type is created by the table DDL
    # itself (SQLAlchemy emits ``CREATE TYPE assessmentstatus`` implicitly
    # when ``assessments`` is created on PostgreSQL — verified live at
    # BCMP-006: an explicit ``op.execute(CREATE TYPE ...)`` + the implicit
    # emission collide with DuplicateObject). SQLite skips the type
    # entirely (the enum column compiles to VARCHAR via
    # ``create_type=False`` — enables the shared migration test on sqlite).
    bind = op.get_bind()
    is_postgres = bind.dialect.name != "sqlite"

    assessment_status = sa.Enum(
        "SCHEDULED", "IN_PROGRESS", "COMPLETED", "PUBLISHED",
        name="assessmentstatus",
        create_type=False,
    )

    op.create_table(
        "assessments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        # ADR-027 tenant-by-construction (ADR-034 §6) — greenfield table
        # carries tenant_id only (no legacy reader needs a school_id alias).
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # Reference identity (ADR-034 §8, R-2) — FK anchors to the
        # modernized Program/Level BCs; NOT NULL (no unanchored
        # assessments). Level belongs to Program (levels carry program_id —
        # FK topology parity checked at the application layer).
        sa.Column("program_id", sa.String(length=36), nullable=False),
        sa.Column("level_id", sa.String(length=36), nullable=False),
        # Optional group link (empty-safe — program/level-wide assessments).
        sa.Column("group_id", sa.String(length=36), nullable=True),
        # Ratified minimal lifecycle (ADR-034 §7).
        sa.Column(
            "status",
            assessment_status,
            nullable=False,
            server_default=sa.text("'SCHEDULED'"),
        ),
        # Ratified scheduling field (ADR-034 §5.2 — typed DATE).
        sa.Column("scheduled_date", sa.Date(), nullable=True),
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
        "assessment_results",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # FK to the assessment — CASCADE mirrors the island contract
        # ondelete; the DDD repository guards deletion itself
        # (ADR-034 §5.6).
        sa.Column(
            "assessment_id",
            sa.String(length=36),
            nullable=False,
        ),
        # Reference identity (ADR-034 §8, R-2) — FK anchor to `students`;
        # NOT NULL (a result is per-student, never unanchored).
        sa.Column("student_id", sa.String(length=36), nullable=False),
        # Ratified outcome fields (ADR-034 §5.3). Nullable — results are
        # recorded after the roster is created (ADR-034 §7 RecordResult).
        sa.Column("overall_score", sa.Numeric(6, 2), nullable=True),
        sa.Column("overall_grade", sa.String(length=2), nullable=True),
        sa.Column("pass_fail", sa.String(length=5), nullable=True),
        sa.Column("teacher_comments", sa.Text(), nullable=True),
        # Ambient ICurrentUser identity + audit (empty-safe).
        sa.Column("recorded_by", sa.String(length=100), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "assessment_notes",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # FK to the assessment — CASCADE mirrors the island contract ondelete;
        # the DDD repository guards deletion itself (ADR-034 §5.6).
        sa.Column(
            "assessment_id",
            sa.String(length=36),
            nullable=False,
        ),
        sa.Column("content", sa.String(length=2000), nullable=False),
        # Ambient ICurrentUser identity (empty-safe; no actor column).
        sa.Column("created_by", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # Unique — one result per student per assessment (ADR-034 §5.3; island
    # entity invariant `_find_result`). PostgreSQL only: SQLite cannot ALTER
    # ADD CONSTRAINT (BCMP-003/004/005/006 precedent) — the sqlite core
    # table definition carries the inline UniqueConstraint instead.
    if is_postgres:
        op.create_unique_constraint(
            "uq_assessment_result_per_student",
            "assessment_results",
            ["assessment_id", "student_id"],
        )

    op.create_index(
        "ix_assessments_tenant_id",
        "assessments",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_assessment_results_tenant_id",
        "assessment_results",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_assessment_results_assessment_id",
        "assessment_results",
        ["assessment_id"],
        unique=False,
    )
    op.create_index(
        "ix_assessment_results_student_id",
        "assessment_results",
        ["student_id"],
        unique=False,
    )
    op.create_index(
        "ix_assessment_notes_tenant_id",
        "assessment_notes",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_assessment_notes_assessment_id",
        "assessment_notes",
        ["assessment_id"],
        unique=False,
    )

    # FKs live on PostgreSQL (production schema); SQLite (test-only
    # runner — tests/infrastructure/identity migration test) cannot ALTER
    # ADD CONSTRAINT (BCMP-003/004/005/006 precedent: additive migrations
    # add no FK DDL on sqlite).
    if is_postgres:
        op.create_foreign_key(
            "fk_assessments_program_id",
            "assessments",
            "programs",
            ["program_id"],
            ["id"],
        )
        op.create_foreign_key(
            "fk_assessments_level_id",
            "assessments",
            "levels",
            ["level_id"],
            ["id"],
        )
        op.create_foreign_key(
            "fk_assessments_group_id",
            "assessments",
            "groups",
            ["group_id"],
            ["id"],
        )
        op.create_foreign_key(
            "fk_assessment_results_student_id",
            "assessment_results",
            "students",
            ["student_id"],
            ["id"],
        )
        op.create_foreign_key(
            "fk_assessment_results_assessment_id",
            "assessment_results",
            "assessments",
            ["assessment_id"],
            ["id"],
            ondelete="CASCADE",
        )
        op.create_foreign_key(
            "fk_assessment_notes_assessment_id",
            "assessment_notes",
            "assessments",
            ["assessment_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.drop_constraint(
            "fk_assessment_notes_assessment_id",
            "assessment_notes",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_assessment_results_assessment_id",
            "assessment_results",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_assessment_results_student_id",
            "assessment_results",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_assessments_group_id",
            "assessments",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_assessments_level_id",
            "assessments",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_assessments_program_id",
            "assessments",
            type_="foreignkey",
        )
        op.drop_constraint(
            "uq_assessment_result_per_student",
            "assessment_results",
            type_="unique",
        )
    op.drop_index("ix_assessment_notes_assessment_id", table_name="assessment_notes")
    op.drop_index("ix_assessment_notes_tenant_id", table_name="assessment_notes")
    op.drop_index("ix_assessment_results_student_id", table_name="assessment_results")
    op.drop_index("ix_assessment_results_assessment_id", table_name="assessment_results")
    op.drop_index("ix_assessment_results_tenant_id", table_name="assessment_results")
    op.drop_index("ix_assessments_tenant_id", table_name="assessments")
    op.drop_table("assessment_notes")
    op.drop_table("assessment_results")
    op.drop_table("assessments")
    if bind.dialect.name != "sqlite":
        op.execute("DROP TYPE assessmentstatus")