from __future__ import annotations

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# ADR-037 §18.5 (AMENDMENT A1) — the two authorized tables of ACT-26,
# created by migration ``a7b8c9d0e1f2``. FKs live in PG (core tables mirror
# shapes only — BCMP-002..006 precedent, and the ACT-24 placement tables
# immediately before this one).
#
# **"Two tables, one enum, and the single identity-only reference column of
# §18.6 — and nothing else."** §18.5 is the whole of the exception to §8's
# "no new tables, no new enums", and its column lists are reproduced here
# exactly.
#
# ABSENT BY RULING, on ``guardians``:
#   * **no ``email``** — R-9's "no guardian machinery (email etc.)" names it
#   * no ``address``, ``national_id``, ``occupation``, ``notes``, ``status``
#     or ``is_active`` — no production evidence, and §4 gives a guardian no
#     lifecycle
#   * **no unique constraint of any kind** — "Two guardians may share a name
#     and a phone. A uniqueness rule here would be an invented deduplication
#     policy (§18.10 item 1)." ACT-26 field 15 names adding one as a risk
#   * no ``payer_id``, ``is_payer``, ``payer_type``, ``billing_*``,
#     ``account_*``, ``balance`` or ``discount_*`` — §18.7, OD-8 in terms;
#     not even nullable "for later"
#
# ABSENT BY RULING, on ``student_guardians``:
#   * no ``is_primary``, ``is_emergency_contact``, ``can_pick_up`` or
#     ``custody_status``, and no ordering column — §18.10 item 4
#   * no ``family_id``, ``household``, sibling count or cached sibling list
#     — siblings are a read over this table (§18.6), never stored
#
# AND NOT HERE AT ALL: no ``parent_id``/``guardian_id``/``family_id`` column
# on ``students`` (§18.6 — "the link table is not one option among two, it is
# the only representable shape"), and no change to
# ``students.guardian_name``/``guardian_phone``, which are retained,
# unchanged, not deprecated, and **never synchronised by code in either
# direction**.
#
# ``guardianrelationship`` is a **NEW** PG type: it is created by
# ``sa.Enum(...).create()`` in the upgrade and dropped on downgrade, so this
# is not the ``ALTER TYPE ... ADD VALUE`` case and **no autocommit block is
# involved** (§18.5 (3); identical to the ``placementteststatus`` distinction
# ADR-033 §20.6 ruled — do NOT copy the ``enrollmentstatus`` mechanics).
# ``create_type=False`` here because the migration owns the type; sqlite
# compiles the column to VARCHAR.
#
# Tenant-by-construction (TI-1): ``tenant_id`` NOT NULL on both tables from
# their FIRST migration, never backfilled later. ``version`` is the
# ConcurrencyToken (ADR-028 P4) on both — a guardian is edited and a
# mis-entered ``relationship`` is corrected in place — and is never exposed
# at the API boundary (§18.9).
metadata = MetaData()

guardian_relationship_type = PgEnum(
    "FATHER",
    "MOTHER",
    "OTHER",
    name="guardianrelationship",
    create_type=False,
)

guardians_table = Table(
    "guardians",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # The ADR-027 mirror, identical to ``students`` (FK -> schools.id in PG).
    Column("school_id", String(36), nullable=False),
    # The width of ``students.guardian_name`` EXACTLY (§18.5) — "so no live
    # value could fail to move". Nothing moves any value today: §18.10 item 8
    # withholds the backfill, because a backfill contains a deduplication rule.
    Column("full_name", String(150), nullable=False),
    # Parity with ``students.first_name_ar``/``last_name_ar`` (migration
    # d4e5f6a7b8c9). Independent and nullable: no transliteration and no
    # auto-fill from ``full_name`` — P-07 forbids it.
    Column("full_name_ar", String(150), nullable=True),
    # The width of ``students.guardian_phone`` EXACTLY (§18.5).
    Column("phone", String(30), nullable=True),
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    # NO UniqueConstraint — see the header. Two guardians may share a name
    # and a phone.
)

student_guardians_table = Table(
    "student_guardians",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # FK -> students.id in PG. The student side of the association.
    Column("student_id", String(36), nullable=False),
    # FK -> guardians.id in PG. The person side.
    Column("guardian_id", String(36), nullable=False),
    # Three labels, Product Truth §4 verbatim (father / mother / other) —
    # "nothing else may be added to the type under this authorization".
    Column("relationship", guardian_relationship_type, nullable=False),
    # ConcurrencyToken (ADR-028 P4) — §18.5: "a mis-entered ``relationship``
    # is corrected by UPDATE, so P4 applies".
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    # Ambient ICurrentUser identity, capture-only and empty-safe.
    Column("created_by", String(36), nullable=True),
    # One link per pair (§18.5): the relationship kind is an ATTRIBUTE of the
    # pair, not part of its key — "the same person is not simultaneously
    # father and mother of one student". The named constraint is created by
    # the PG migration and declared inline here for the sqlite test schema
    # (BCMP-006/007 precedent).
    UniqueConstraint(
        "tenant_id",
        "student_id",
        "guardian_id",
        name="uq_student_guardian_pair",
    ),
)
