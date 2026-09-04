"""ACT-26 — Guardian identity and the guardian-student link.

Additive-only (ADR-028). Authorized by **ADR-037 §18.5 (AMENDMENT A1)**, whose
own words are the boundary of this revision:

    "Two tables, one enum, and the single identity-only reference column of
    §18.6 — and nothing else."

The reference column of §18.6 (a nullable ``admission_requests.guardian_id``) is
**ACT-27's** change and is deliberately NOT in this revision. What ships here is
the two tables and the one enum.

``guardians`` (nine columns) — the person, once, reusable across siblings.
``full_name`` is ``String(150)``, the width of ``students.guardian_name``
exactly, and ``phone`` is ``String(30)``, the width of
``students.guardian_phone`` exactly (§18.5), "so no live value could fail to
move" — though **nothing moves today**: §18.10 item 8 withholds the backfill
because any backfill would embed a deduplication rule. ``full_name_ar`` mirrors
the ``students.first_name_ar``/``last_name_ar`` parity of ``d4e5f6a7b8c9``:
independent, nullable, never transliterated or auto-filled from ``full_name``
(P-07).

**There is NO unique constraint on ``guardians``** — §18.5: "Two guardians may
share a name and a phone. A uniqueness rule here would be an invented
deduplication policy (§18.10 item 1)." Plan ACT-26 field 15 names adding one as
a risk to this act; it is not added, on any column or combination.

``student_guardians`` (nine columns) — the association, and the reason §18.6
forbids a ``parent_id`` column outright: "a column cannot express two guardians
for one student or one guardian for many students". ``uq_student_guardian_pair``
allows one row per ``(tenant_id, student_id, guardian_id)`` because "the
relationship kind is an *attribute* of the pair, not part of its key — the same
person is not simultaneously father and mother of one student"; a mis-entered
``relationship`` is therefore corrected by UPDATE, which is why the table carries
a ``version`` ConcurrencyToken (ADR-028 P4). Deleting a link row is the **single
authorized physical delete** of this amendment, and it removes the link only —
the ``guardians`` row is retained (§18.10 item 2).

**The new enum, and why it is not the ``enrollmentstatus`` case.**
``guardianrelationship`` (FATHER / MOTHER / OTHER — Product Truth §4 verbatim,
"three labels; nothing else may be added to the type under this authorization")
is a **new type**, created here by ``sa.Enum(...).create()`` and dropped on
downgrade. That is a CREATE TYPE, not the ``ALTER TYPE … ADD VALUE`` of
``a1b2c3d4e5f7``, so **no ``autocommit_block`` is used** — plan ACT-26 field 15
names using one here as a risk — and PostgreSQL's "no DROP VALUE" caveat does
not apply: this downgrade is complete and reversible. ``create_type=False`` on
the column type keeps ``create_table`` from emitting a second CREATE TYPE, the
DuplicateObject collision BCMP-006 hit live. SQLite compiles the column to
VARCHAR, which is what lets the shared migration tests run on sqlite. This is the
``placementteststatus`` precedent of ``f6a7b8c4d5e6`` immediately before it.

``tenant_id`` is NOT NULL on both tables from this, their first migration (TI-1)
— never nullable-then-backfilled.

**Not touched, by ruling (§18.6).** ``students.guardian_name``,
``students.guardian_phone``, ``admission_requests.guardian_name`` and
``admission_requests.guardian_phone`` are retained exactly as they are: not
altered, not dropped, not deprecated, not renamed, and **never synchronised by
code in either direction**. No column is added to ``students`` — no
``parent_id``, no ``guardian_id``, no ``family_id`` — because "the link table is
not one option among two, it is the only representable shape".

Explicitly NOT created (§18.5 / §18.7 / §18.8 / plan ACT-26 field 11):
  * no ``payer_id``, ``is_payer``, ``payer_type``, ``billing_*``, ``account_*``,
    ``balance`` or ``discount_*`` column anywhere — §18.7 ships the party model
    with no financial hook at all, "not even nullable 'for later'"; it discharges
    §16.2 blocker 1 only, and family billing plus the sibling discount stay
    NOT_DECIDED (OD-8, GD-12, E-14, GOV-10)
  * no ``family_id``, no ``families``/``households`` table, no sibling count and
    no cached sibling list — siblings are a read over ``student_guardians``
    (§18.6), derived on every call
  * no ``email`` on ``guardians`` — R-9's "no guardian machinery (email etc.)"
    names it; no ``address``, ``national_id``, ``occupation``, ``notes``,
    ``status`` or ``is_active`` either (a guardian has no lifecycle)
  * no ``is_primary``, ``is_emergency_contact``, ``can_pick_up``,
    ``custody_status`` or ordering column on the link — §18.10 item 4
  * no ``persons``/``parties``/``parents`` table and no ``Sibling*`` object —
    §18.8 keeps every one of those names forbidden
  * no permission-catalogue row — §18.9 authorizes **zero** new codes; guardians
    are gated by ``students.view``/``students.create``/``students.update``
  * no guardian-portal table, user row or credential — §18.10 item 7
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import context, op

revision = "a7b8c9d0e1f2"
# The single head current at implementation (§18.5's own instruction). The ADR
# text names ``f6a7b8c9d0e1`` "at the date of this ruling"; the live head when
# ACT-26 was implemented is ACT-24's ``f6a7b8c4d5e6``, verified with
# ``alembic heads`` before writing this file.
down_revision = "f6a7b8c4d5e6"
branch_labels = None
depends_on = None

_GUARDIANS = "guardians"
_LINKS = "student_guardians"
_ENUM_NAME = "guardianrelationship"


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def _relationship_type() -> sa.Enum:
    """The ``guardianrelationship`` type object — three labels, no more.

    ``create_type=False`` so ``create_table`` does not emit a second CREATE TYPE
    beside the explicit ``.create()`` below (the BCMP-006 DuplicateObject
    collision). On sqlite this compiles to VARCHAR."""
    return sa.dialects.postgresql.ENUM(
        "FATHER",
        "MOTHER",
        "OTHER",
        name=_ENUM_NAME,
        create_type=False,
    )


def upgrade() -> None:
    """Create ``guardians`` and ``student_guardians`` (ADR-037 §18.5)."""
    relationship_type = _relationship_type()

    # CREATE TYPE — a NEW type, so no autocommit block and no ADD VALUE.
    if _is_postgresql():
        relationship_type.create(op.get_bind(), checkfirst=True)

    op.create_table(
        _GUARDIANS,
        sa.Column("id", sa.String(length=36), primary_key=True),
        # TI-1: tenant_id NOT NULL from the table's first migration.
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # The ADR-027 mirror, identical to ``students`` (FK -> schools.id).
        sa.Column("school_id", sa.String(length=36), nullable=False),
        # The width of ``students.guardian_name`` EXACTLY (§18.5).
        sa.Column("full_name", sa.String(length=150), nullable=False),
        # Independent and nullable — never derived from ``full_name`` (P-07).
        sa.Column("full_name_ar", sa.String(length=150), nullable=True),
        # The width of ``students.guardian_phone`` EXACTLY (§18.5).
        sa.Column("phone", sa.String(length=30), nullable=True),
        # ConcurrencyToken (ADR-028 P4) — a guardian's three columns are
        # editable, so the guard has real work to do. Never exposed (§18.9).
        sa.Column(
            "version", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        # NO UniqueConstraint, on any column or combination — see the header.
    )

    op.create_table(
        _LINKS,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        # FK -> students.id in PG. The student side of the association.
        sa.Column("student_id", sa.String(length=36), nullable=False),
        # FK -> guardians.id in PG. The person side.
        sa.Column("guardian_id", sa.String(length=36), nullable=False),
        # Three labels, Product Truth §4 verbatim. No label is a rank: §18.10
        # item 4 leaves a primary guardian undecided.
        sa.Column("relationship", relationship_type, nullable=False),
        # ConcurrencyToken — §18.5: "a mis-entered ``relationship`` is
        # corrected by UPDATE, so P4 applies".
        sa.Column(
            "version", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        # Ambient ICurrentUser identity, capture-only and empty-safe.
        sa.Column("created_by", sa.String(length=36), nullable=True),
        # One link per pair — the relationship kind is an ATTRIBUTE of the pair,
        # not part of its key (§18.5). Declared inline so the sqlite test schema
        # carries it too (BCMP-006/007 precedent).
        sa.UniqueConstraint(
            "tenant_id",
            "student_id",
            "guardian_id",
            name="uq_student_guardian_pair",
        ),
    )

    # The §18.5 index set exactly — three, and all NON-UNIQUE. "Nothing else."
    # Both link directions are indexed because both are ratified reads (§18.2
    # ruling 2), and the guardians index is on ``phone`` because search-and-
    # reuse looks a guardian up by phone; it is not unique, because uniqueness
    # here would be the deduplication policy §18.10 item 1 withholds.
    op.create_index(
        "ix_student_guardians_tenant_student",
        _LINKS,
        ["tenant_id", "student_id"],
        unique=False,
    )
    op.create_index(
        "ix_student_guardians_tenant_guardian",
        _LINKS,
        ["tenant_id", "guardian_id"],
        unique=False,
    )
    op.create_index(
        "ix_guardians_tenant_phone",
        _GUARDIANS,
        ["tenant_id", "phone"],
        unique=False,
    )

    # FKs live on PostgreSQL (production schema); SQLite cannot ALTER ADD
    # CONSTRAINT — house precedent a4e8c2f9b1d6.
    #
    # **No ``ondelete`` on any of the three.** §18.10 item 2: "No ``DELETE`` on
    # ``guardians``, no cascade from ``students``, no orphan cleanup." Students
    # are never physically deleted either (ADR-037 R-1 — deactivation replaces
    # delete), so a CASCADE would be unreachable machinery encoding a deletion
    # policy no source ratifies.
    if _is_postgresql():
        op.create_foreign_key(
            "fk_guardians_school_id",
            _GUARDIANS,
            "schools",
            ["school_id"],
            ["id"],
        )
        op.create_foreign_key(
            "fk_student_guardians_student_id",
            _LINKS,
            "students",
            ["student_id"],
            ["id"],
        )
        op.create_foreign_key(
            "fk_student_guardians_guardian_id",
            _LINKS,
            _GUARDIANS,
            ["guardian_id"],
            ["id"],
        )


def downgrade() -> None:
    """Reverse order — FKs, indexes, tables, then the type.

    Complete and reversible: ``guardianrelationship`` is a new type created by
    this revision, so dropping it restores the prior schema exactly (unlike an
    ``ADD VALUE``, which PostgreSQL cannot undo)."""
    if _is_postgresql():
        op.drop_constraint(
            "fk_student_guardians_guardian_id", _LINKS, type_="foreignkey"
        )
        op.drop_constraint(
            "fk_student_guardians_student_id", _LINKS, type_="foreignkey"
        )
        op.drop_constraint(
            "fk_guardians_school_id", _GUARDIANS, type_="foreignkey"
        )

    op.drop_index("ix_guardians_tenant_phone", table_name=_GUARDIANS)
    op.drop_index("ix_student_guardians_tenant_guardian", table_name=_LINKS)
    op.drop_index("ix_student_guardians_tenant_student", table_name=_LINKS)

    op.drop_table(_LINKS)
    op.drop_table(_GUARDIANS)

    if _is_postgresql():
        _relationship_type().drop(op.get_bind(), checkfirst=True)
