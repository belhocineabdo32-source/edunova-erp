from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
)
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# ADR-033 §20.6 (Amendment A2) item 2 — ``admission_placement_tests``. Created
# by migration ``f6a7b8c4d5e6`` (ACT-24); FKs live in PG (core tables mirror
# shapes only — BCMP-002..006 precedent).
#
# THE COLUMN SET IS §20.6's TABLE EXACTLY — ten columns, and the amendment's
# "Four items, and nothing else" applies to their contents too. Absent by
# ruling: **no ``author`` and no ``category`` column** (§20.6 says so in as many
# words), no score, no band, no grade, no threshold, no mapping column, and no
# fee, price or amount of any kind (ACT-24 field 14).
#
# THE APPLICANT IS REACHED, NEVER COPIED. ``admission_request_id`` is the only
# anchor to the person: §20.6 — "the applicant identity is reached through the
# request, **never copied** — R-4's capture-only rule stands, and no applicant
# name, phone or guardian field may appear on this table".
#
# ``requires_flag_at_scheduling`` IS PRECEDENCE RULE 2 MADE DURABLE (§20.5): the
# value of ``programs.requires_placement_test`` that was actually used, recorded
# rather than re-derived. It is a stored fact, not a cache — a program that
# flips the flag tomorrow must not retro-explain a test scheduled today, which
# is why this is a column and not a join.
#
# ``status`` maps to the **new** PG enum ``placementteststatus`` (SCHEDULED /
# COMPLETED / CANCELLED — "three states, linear, no branch; a placement test is
# not a workflow"). §20.6 enum mechanics: the type is CREATED by
# ``sa.Enum(...).create()`` in the ACT-24 upgrade and dropped on downgrade, so
# this is not the ``ALTER TYPE ... ADD VALUE`` case and no autocommit block is
# involved. ``create_type=False`` here because the migration owns the type;
# sqlite compiles the column to VARCHAR.
#
# Tenant-by-construction (TI-1): ``tenant_id`` NOT NULL from this table's FIRST
# migration. ``version`` is the ConcurrencyToken (ADR-028 P4) — the aggregate
# has one transition (``complete``), so the guard has real work to do — and it
# is never exposed at the API boundary.
metadata = MetaData()

placement_test_status_type = PgEnum(
    "SCHEDULED",
    "COMPLETED",
    "CANCELLED",
    name="placementteststatus",
    create_type=False,
)

admission_placement_tests_table = Table(
    "admission_placement_tests",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # FK anchor to ``admission_requests.id``. NOT NULL: a placement test that
    # answers for no request has no applicant, and the applicant is only
    # reachable this way.
    Column("admission_request_id", String(36), nullable=False),
    # The Program whose flag was evaluated (§20.6). Reference identity only —
    # no program name, code or snapshot (R-2).
    Column("program_id", String(36), nullable=False),
    # §20.5 rule 2 — the flag value actually used, recorded not re-derived.
    Column("requires_flag_at_scheduling", Boolean, nullable=False),
    Column("status", placement_test_status_type, nullable=False),
    # §20.6 — DATE nullable (ADR-034 §5.2 typed-DATE precedent). Nullable
    # because a test may be recorded as required before a date is agreed; no
    # default date is invented and nothing schedules itself.
    Column("scheduled_date", Date(), nullable=True),
    # ConcurrencyToken (ADR-028 P4).
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    # Ambient ICurrentUser identity, empty-safe (ADR-033 §5.4 / ADR-034 §5.3).
    Column("created_by", String(100), nullable=True),
)
