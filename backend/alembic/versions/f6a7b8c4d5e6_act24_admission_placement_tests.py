"""ACT-24 — Admission placement tests, results and level overrides.

Additive-only (ADR-028). Authorized by **ADR-033 §20.6 (Amendment A2)**, items
2, 3 and 4 of four — item 1 (``programs.requires_placement_test``) shipped in
``e5f6a7b8c3d4`` (ACT-23) and is not touched here.

Three tables, and §20.6's own words are the boundary: "Four items, and nothing
else."

``admission_placement_tests`` (item 2, eleven columns) — one row per placement
test. ``admission_request_id`` is the **only** anchor to the person: "the
applicant identity is reached through the request, **never copied** — R-4's
capture-only rule stands". §20.6 also rules out two columns by name: "**No
``author`` and no ``category`` column**". ``requires_flag_at_scheduling`` is
§20.5 rule 2 made durable — the flag value actually used, stored rather than
re-derived, so a program that flips the flag tomorrow cannot retro-explain a
test scheduled today.

``admission_placement_results`` (item 3, ten columns) — at most one per test,
enforced by ``uq_placement_result_per_test``. ``raw_outcome`` is free text:
"**Not a score, not a grade, not a band**". ``recommended_level_id`` is NOT
NULL and "**Recorded as a human judgment, never computed**".

``admission_placement_level_overrides`` (item 4, eight columns) —
**append-only**, which is why it has no ``version`` column (§11 leaf precedent,
``admission_request_status_history``): nothing contends for a row that is only
ever inserted. §20.6: "**No UPDATE and no DELETE path may exist at any layer**
… An override never rewrites ``recommended_level_id``; it is recorded *beside*
it."

``tenant_id`` is NOT NULL on all three from this, their first migration (TI-1).

**The new enum, and why it is not the ADR-033 §11 case.** ``placementteststatus``
(SCHEDULED / COMPLETED / CANCELLED — "three states, linear, no branch; a
placement test is not a workflow") is a **new type**, created here by
``sa.Enum(...).create()`` and dropped on downgrade. That is a CREATE TYPE, not
the ``ALTER TYPE ... ADD VALUE`` of ``a1b2c3d4e5f7``, so **no
``autocommit_block``** is needed and the "PostgreSQL has no DROP VALUE" caveat
does not apply — this downgrade is complete and reversible. ``create_type=False``
on the column type keeps the table DDL from emitting a second CREATE TYPE, which
is the DuplicateObject collision BCMP-006 hit live. SQLite skips the type and
compiles the column to VARCHAR, which is what lets the shared migration tests run
on sqlite.

**No derivation object of any kind is created here** (§20.6, plan ACT-24 field
12): no scoring-band table, no threshold column, no mapping table, no default
level, and no fee, price or amount column anywhere (field 14 — the 500 DA
placement fee is CR-A6, blocked by GOV-09).

Explicitly NOT created (§20.6 / §20.8 / plan ACT-24 field 14):
  * no ``PlacementPolicy`` table and no ``placement_score`` /
    ``placement_band`` / ``placement_grade`` column — §20.8 keeps every one of
    those names forbidden and §20.10 item 2 leaves scoring undecided
  * no retake table, column or flag — §20.6 permits multiple test rows per
    request only because forbidding it would need a constraint no source
    justifies, and "permission by silence is not authorization to build a retake
    flow" (§20.10 item 1)
  * nothing in the Assessment BC: no ``assessment_type`` value, no new
    assessment table and no column on one — ADR-034 §13's freeze is narrowed for
    the ``admission_placement_*`` prefix only
  * no change to ``admission_requests``: placement is a precondition of a
    transition, not a state (§20.7), so no status column, no new
    ``admissionstatus`` value and no projection column is touched, and
    ``WAITING_PLACEMENT`` is left exactly as ACT-17 shipped it
  * no enrollment or group table, column or FK — a result mutates no enrollment
    (field 12) and E-1 forbids Admission to write enrollment persistence
  * no permission-catalogue row — §20.9 authorizes zero new codes
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import context, op

revision = "f6a7b8c4d5e6"
down_revision = "e5f6a7b8c3d4"
branch_labels = None
depends_on = None

_TESTS = "admission_placement_tests"
_RESULTS = "admission_placement_results"
_OVERRIDES = "admission_placement_level_overrides"
_ENUM_NAME = "placementteststatus"


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def _status_type() -> sa.Enum:
    """The ``placementteststatus`` type object.

    ``create_type=False`` so ``create_table`` does not emit a second CREATE TYPE
    beside the explicit ``.create()`` below — the DuplicateObject collision
    BCMP-006 verified live. On sqlite this compiles to VARCHAR."""
    return sa.dialects.postgresql.ENUM(
        "SCHEDULED",
        "COMPLETED",
        "CANCELLED",
        name=_ENUM_NAME,
        create_type=False,
    )


def upgrade() -> None:
    """Create the three placement tables (ADR-033 §20.6 items 2-4)."""
    status_type = _status_type()

    # CREATE TYPE — a new type, so no autocommit block and no ADD VALUE.
    if _is_postgresql():
        status_type.create(op.get_bind(), checkfirst=True)

    op.create_table(
        _TESTS,
        sa.Column("id", sa.String(length=36), primary_key=True),
        # TI-1: tenant_id NOT NULL from the table's first migration.
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # The ONLY anchor to the applicant (§20.6 — reached, never copied).
        sa.Column(
            "admission_request_id", sa.String(length=36), nullable=False
        ),
        # The Program whose flag was evaluated. Reference identity only (R-2).
        sa.Column("program_id", sa.String(length=36), nullable=False),
        # §20.5 rule 2 — the flag actually used, recorded not re-derived.
        sa.Column(
            "requires_flag_at_scheduling", sa.Boolean(), nullable=False
        ),
        sa.Column("status", status_type, nullable=False),
        # Nullable: a test may be recorded before a date is agreed, and no
        # default date is invented.
        sa.Column("scheduled_date", sa.Date(), nullable=True),
        # ConcurrencyToken (ADR-028 P4) — one transition, SCHEDULED ->
        # COMPLETED, so the guard has real work to do.
        sa.Column(
            "version", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        # Ambient ICurrentUser identity, capture-only and empty-safe. NOT an
        # ``author`` column — §20.6 forbids that name outright.
        sa.Column("created_by", sa.String(length=100), nullable=True),
    )

    op.create_table(
        _RESULTS,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # At most one result per test (§20.6 item 3). The constraint is the
        # reason ``get_by_test`` returns an entity rather than a list, and the
        # last of the three guards against a second result.
        sa.Column("placement_test_id", sa.String(length=36), nullable=False),
        # §20.6 — free text beside the level: "Not a score, not a grade, not a
        # band". Nothing parses it, here or at any other layer.
        sa.Column("raw_outcome", sa.String(length=2000), nullable=True),
        # §20.6 — "Recorded as a human judgment, never computed". NOT NULL, and
        # deliberately without a server default: §20.6 forbids a default level.
        sa.Column("recommended_level_id", sa.String(length=36), nullable=False),
        sa.Column("recorded_by", sa.String(length=100), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "version", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "placement_test_id", name="uq_placement_result_per_test"
        ),
    )

    op.create_table(
        _OVERRIDES,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # The recommendation this override stands BESIDE — never over it.
        sa.Column("placement_result_id", sa.String(length=36), nullable=False),
        sa.Column(
            "overridden_to_level_id", sa.String(length=36), nullable=False
        ),
        # Nullable (§20.6): an override is valid without a written
        # justification, and requiring one would invent an unratified rule.
        sa.Column("reason", sa.String(length=2000), nullable=True),
        sa.Column("decided_by", sa.String(length=100), nullable=True),
        # Server-generated, so an append-only row cannot be backdated.
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        # NO ``version`` column — append-only leaf (§11 precedent). Nothing
        # contends for a row that is only ever inserted, and §20.6 leaves no
        # UPDATE path that could need a guard.
    )

    # Tenant-scoped lookup indexes — the ACT-24 field 9 set exactly.
    op.create_index(
        "ix_admission_placement_tests_tenant_request",
        _TESTS,
        ["tenant_id", "admission_request_id"],
        unique=False,
    )
    op.create_index(
        "ix_admission_placement_results_tenant_test",
        _RESULTS,
        ["tenant_id", "placement_test_id"],
        unique=False,
    )
    op.create_index(
        "ix_admission_placement_level_overrides_tenant_result",
        _OVERRIDES,
        ["tenant_id", "placement_result_id"],
        unique=False,
    )

    # FKs live on PostgreSQL (production schema); SQLite cannot ALTER ADD
    # CONSTRAINT — house precedent a4e8c2f9b1d6. Each FK anchors to the parent
    # inside Admission's own island; there is no FK to ``levels`` or
    # ``programs`` (cross-BC reference identity is validated by the frozen
    # readers, not by the schema — R-2/§9), and none to ``enrollments`` (E-1).
    if _is_postgresql():
        op.create_foreign_key(
            "fk_admission_placement_tests_admission_request_id",
            _TESTS,
            "admission_requests",
            ["admission_request_id"],
            ["id"],
            ondelete="CASCADE",
        )
        op.create_foreign_key(
            "fk_admission_placement_results_placement_test_id",
            _RESULTS,
            _TESTS,
            ["placement_test_id"],
            ["id"],
            ondelete="CASCADE",
        )
        op.create_foreign_key(
            "fk_admission_placement_level_overrides_placement_result_id",
            _OVERRIDES,
            _RESULTS,
            ["placement_result_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    """Reverse order — FKs, indexes, tables, then the type.

    Complete and reversible: the enum is a new type created by this revision, so
    dropping it restores the prior schema exactly (unlike an ``ADD VALUE``,
    which PostgreSQL cannot undo)."""
    if _is_postgresql():
        op.drop_constraint(
            "fk_admission_placement_level_overrides_placement_result_id",
            _OVERRIDES,
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_admission_placement_results_placement_test_id",
            _RESULTS,
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_admission_placement_tests_admission_request_id",
            _TESTS,
            type_="foreignkey",
        )

    op.drop_index(
        "ix_admission_placement_level_overrides_tenant_result",
        table_name=_OVERRIDES,
    )
    op.drop_index(
        "ix_admission_placement_results_tenant_test", table_name=_RESULTS
    )
    op.drop_index(
        "ix_admission_placement_tests_tenant_request", table_name=_TESTS
    )

    op.drop_table(_OVERRIDES)
    op.drop_table(_RESULTS)
    op.drop_table(_TESTS)

    if _is_postgresql():
        _status_type().drop(op.get_bind(), checkfirst=True)
