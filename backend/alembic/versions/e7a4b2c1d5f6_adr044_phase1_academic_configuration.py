"""ADR-044 Phase 1 — Academic Configuration Foundation (Q1–Q3).

Data-preserving structural migration:

Q1 — creates ``curricula`` (Program → 0..N Curriculum):
  * id/school_id/tenant_id/program_id + code(20)/name(100)/description(255)/
    display_order/is_active + audit columns + version (ConcurrencyToken)
  * uq_curriculum_code_per_program (code unique per program)
  * ix_curricula_school_id / ix_curricula_program_id / ix_curricula_tenant_id

Q2 — ``levels``: Curriculum becomes the authoritative parent (supersedes
  the ADR-031 program-owned Level; governance: ADR-044 §11 Q2):
  * levels.curriculum_id added (nullable) → backfilled deterministically
    from the DEFAULT curriculum created per program (see below) → NOT NULL
  * uq_level_code_per_program → uq_level_code_per_curriculum
  * ix_levels_program_id → ix_levels_curriculum_id; program_id dropped

Q3 — creates ``scopes`` (Level → 0..N Scope/Unit):
  * id/school_id/tenant_id/level_id + code(20)/name(100)/description(255)/
    display_order/is_active + audit columns + version
  * uq_scope_code_per_level (code unique per level)
  * ix_scopes_school_id / ix_scopes_level_id / ix_scopes_tenant_id

MIGRATION STRATEGY FOR EXISTING LEVEL DATA (deterministic, no business
mapping invented): every existing Program receives ONE DEFAULT curriculum
(code='DEFAULT', name='Default', display_order=1, is_active=1, audit columns
copied from the program) and every existing Level is attached to its
program's DEFAULT curriculum. Rationale: Q2 requires every Level to belong
to exactly one Curriculum; the legacy schema has no curriculum concept, so
there is no source-grounded business mapping available; the per-program
DEFAULT curriculum is the only deterministic mapping that preserves every
Level, keeps the Program↔Level grouping intact through
Level → Curriculum → Program, and creates no orphans. School operators can
rename/split curricula through the new configuration surface afterwards.
No level is deleted, no level id changes, no cross-tenant association is
possible (curricula inherit the program's tenant_id/school_id).

Portability: PostgreSQL takes the native constraint path; SQLite takes the
batch-rebuild path (the shared sqlite migration chain stays green — test
DBs are empty, backfills are no-ops there; downgrade reverses both).
"""

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision = "e7a4b2c1d5f6"
down_revision = "c2a3b4c5d6e7"
branch_labels = None
depends_on = None

CURRICULA_COLUMNS = [
    sa.Column("school_id", sa.String(length=36), nullable=False),
    sa.Column("program_id", sa.String(length=36), nullable=False),
    sa.Column("code", sa.String(length=20), nullable=False),
    sa.Column("name", sa.String(length=100), nullable=False),
    sa.Column("description", sa.String(length=255), nullable=True),
    sa.Column("display_order", sa.Integer(), nullable=False),
    sa.Column("is_active", sa.Boolean(), nullable=False),
    sa.Column("created_at", sa.DateTime(), nullable=False),
    sa.Column("created_by", sa.String(length=36), nullable=True),
    sa.Column("updated_at", sa.DateTime(), nullable=False),
    sa.Column("updated_by", sa.String(length=36), nullable=True),
    sa.Column("tenant_id", sa.String(length=36), nullable=False),
    sa.Column("version", sa.Integer(), nullable=False),
]

SCOPES_COLUMNS = [
    sa.Column("id", sa.String(length=36), primary_key=True),
    sa.Column("school_id", sa.String(length=36), nullable=False),
    sa.Column("level_id", sa.String(length=36), nullable=False),
    sa.Column("code", sa.String(length=20), nullable=False),
    sa.Column("name", sa.String(length=100), nullable=False),
    sa.Column("description", sa.String(length=255), nullable=True),
    sa.Column("display_order", sa.Integer(), nullable=False),
    sa.Column("is_active", sa.Boolean(), nullable=False),
    sa.Column("created_at", sa.DateTime(), nullable=False),
    sa.Column("created_by", sa.String(length=36), nullable=True),
    sa.Column("updated_at", sa.DateTime(), nullable=False),
    sa.Column("updated_by", sa.String(length=36), nullable=True),
    sa.Column("tenant_id", sa.String(length=36), nullable=False),
    sa.Column("version", sa.Integer(), nullable=False),
]


def upgrade() -> None:
    bind = op.get_bind()
    now = datetime.now(UTC).replace(tzinfo=None)

    # ---- Q1: curricula table -------------------------------------------------
    op.create_table(
        "curricula",
        sa.Column("id", sa.String(length=36), nullable=False),
        *CURRICULA_COLUMNS,
        sa.ForeignKeyConstraint(
            ["program_id"], ["programs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["school_id"], ["schools.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "program_id", "code", name="uq_curriculum_code_per_program"
        ),
    )
    op.create_index(
        op.f("ix_curricula_school_id"), "curricula", ["school_id"], unique=False
    )
    op.create_index(
        op.f("ix_curricula_program_id"), "curricula", ["program_id"], unique=False
    )
    op.create_index(
        op.f("ix_curricula_tenant_id"), "curricula", ["tenant_id"], unique=False
    )

    # ---- deterministic DEFAULT curriculum per existing program --------------
    programs = bind.execute(
        sa.text(
            "SELECT id, school_id, tenant_id, created_at, created_by FROM programs"
        )
    ).fetchall()
    for program_id, school_id, tenant_id, created_at, created_by in programs:
        bind.execute(
            sa.text(
                "INSERT INTO curricula (id, school_id, tenant_id, program_id, "
                "code, name, description, display_order, is_active, "
                "created_at, created_by, updated_at, updated_by, version) "
                "VALUES (:id, :sid, :tid, :pid, 'DEFAULT', 'Default', NULL, "
                "1, TRUE, :now, :cby, :now, NULL, 1)"
            ),
            {
                "id": str(uuid.uuid4()),
                "sid": school_id,
                "tid": tenant_id,
                "pid": program_id,
                "now": created_at or now,
                "cby": created_by,
            },
        )

    # ---- Q2: levels → curriculum-scoped --------------------------------------
    if bind.dialect.name == "postgresql":
        op.add_column(
            "levels",
            sa.Column("curriculum_id", sa.String(length=36), nullable=True),
        )
        op.execute(
            "UPDATE levels SET curriculum_id = "
            "(SELECT c.id FROM curricula c WHERE c.program_id = levels.program_id)"
        )
        op.alter_column("levels", "curriculum_id", nullable=False)
        op.create_foreign_key(
            "fk_levels_curriculum_id_curricula",
            "levels", "curricula", ["curriculum_id"], ["id"],
        )
        op.create_index(
            op.f("ix_levels_curriculum_id"),
            "levels", ["curriculum_id"], unique=False,
        )
        op.drop_index(op.f("ix_levels_program_id"), table_name="levels")
        op.drop_constraint(
            "uq_level_code_per_program", "levels", type_="unique",
        )
        op.create_unique_constraint(
            "uq_level_code_per_curriculum", "levels",
            ["curriculum_id", "code"],
        )
        op.drop_constraint(
            "levels_program_id_fkey", "levels", type_="foreignkey",
        )
        op.drop_column("levels", "program_id")
    else:
        # SQLite: batch rebuild (test DBs are empty; backfill is a no-op).
        with op.batch_alter_table("levels") as batch:
            batch.add_column(
                sa.Column("curriculum_id", sa.String(length=36), nullable=True)
            )
        op.execute(
            "UPDATE levels SET curriculum_id = "
            "(SELECT c.id FROM curricula c WHERE c.program_id = levels.program_id)"
        )
        with op.batch_alter_table("levels") as batch:
            batch.alter_column(
                "curriculum_id",
                existing_type=sa.String(length=36),
                nullable=False,
            )
            batch.drop_index(op.f("ix_levels_program_id"))
            batch.drop_constraint(
                "uq_level_code_per_program", type_="unique",
            )
            batch.create_unique_constraint(
                "uq_level_code_per_curriculum", ["curriculum_id", "code"],
            )
            batch.drop_column("program_id")
        op.create_index(
            op.f("ix_levels_curriculum_id"),
            "levels", ["curriculum_id"], unique=False,
        )

    # ---- Q3: scopes table ----------------------------------------------------
    op.create_table(
        "scopes",
        *SCOPES_COLUMNS,
        sa.ForeignKeyConstraint(
            ["level_id"], ["levels.id"],
        ),
        sa.ForeignKeyConstraint(
            ["school_id"], ["schools.id"],
        ),
        sa.UniqueConstraint(
            "level_id", "code", name="uq_scope_code_per_level"
        ),
    )
    op.create_index(
        op.f("ix_scopes_school_id"), "scopes", ["school_id"], unique=False
    )
    op.create_index(
        op.f("ix_scopes_level_id"), "scopes", ["level_id"], unique=False
    )
    op.create_index(
        op.f("ix_scopes_tenant_id"), "scopes", ["tenant_id"], unique=False
    )


def downgrade() -> None:
    bind = op.get_bind()

    # ---- Q3 reverse -----------------------------------------------------------
    op.drop_index(op.f("ix_scopes_tenant_id"), table_name="scopes")
    op.drop_index(op.f("ix_scopes_level_id"), table_name="scopes")
    op.drop_index(op.f("ix_scopes_school_id"), table_name="scopes")
    op.drop_table("scopes")

    # ---- Q2 reverse -----------------------------------------------------------
    if bind.dialect.name == "postgresql":
        op.add_column(
            "levels",
            sa.Column("program_id", sa.String(length=36), nullable=True),
        )
        op.execute(
            "UPDATE levels SET program_id = "
            "(SELECT c.program_id FROM curricula c WHERE c.id = levels.curriculum_id)"
        )
        op.alter_column("levels", "program_id", nullable=False)
        op.create_foreign_key(
            "levels_program_id_fkey",
            "levels", "programs", ["program_id"], ["id"],
        )
        op.drop_index(op.f("ix_levels_curriculum_id"), table_name="levels")
        op.create_index(
            op.f("ix_levels_program_id"),
            "levels", ["program_id"], unique=False,
        )
        op.drop_constraint(
            "uq_level_code_per_curriculum", "levels", type_="unique",
        )
        op.create_unique_constraint(
            "uq_level_code_per_program", "levels", ["program_id", "code"],
        )
        op.drop_constraint(
            "fk_levels_curriculum_id_curricula", "levels", type_="foreignkey",
        )
        op.drop_column("levels", "curriculum_id")
    else:
        with op.batch_alter_table("levels") as batch:
            batch.add_column(
                sa.Column("program_id", sa.String(length=36), nullable=True)
            )
        op.execute(
            "UPDATE levels SET program_id = "
            "(SELECT c.program_id FROM curricula c WHERE c.id = levels.curriculum_id)"
        )
        with op.batch_alter_table("levels") as batch:
            batch.alter_column(
                "program_id",
                existing_type=sa.String(length=36),
                nullable=False,
            )
            batch.drop_index(op.f("ix_levels_curriculum_id"))
            batch.drop_constraint(
                "uq_level_code_per_curriculum", type_="unique",
            )
            batch.create_unique_constraint(
                "uq_level_code_per_program", ["program_id", "code"],
            )
            batch.drop_column("curriculum_id")
        op.create_index(
            op.f("ix_levels_program_id"),
            "levels", ["program_id"], unique=False,
        )

    # ---- Q1 reverse -----------------------------------------------------------
    op.drop_index(op.f("ix_curricula_tenant_id"), table_name="curricula")
    op.drop_index(op.f("ix_curricula_program_id"), table_name="curricula")
    op.drop_index(op.f("ix_curricula_school_id"), table_name="curricula")
    op.drop_table("curricula")
