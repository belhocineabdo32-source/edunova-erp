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

# ADR-033 §20.6 (Amendment A2) item 3 — ``admission_placement_results``, **at
# most one row per test**. Created by migration ``f6a7b8c4d5e6`` (ACT-24); FKs
# live in PG (core tables mirror shapes only).
#
# THE RECOMMENDED LEVEL IS ENTERED, NEVER COMPUTED. §20.6 answers the question
# ACT-24 was blocked on: "``recommended_level_id`` is chosen by whoever records
# the result, ``raw_outcome`` is free text beside it, and **no derivation logic
# may be written** — not a band table, not a threshold constant, not a mapping
# function, not a default." So this table has **no** score, band, grade,
# threshold, weight, percentage, pass/fail or mapping column, and there is no
# companion mapping table anywhere in the tree. ``placement_score``,
# ``placement_band``, ``placement_grade``, ``PlacementScoring`` and any
# mapping-table name remain forbidden vocabulary (§20.8).
#
# ``raw_outcome`` is free text — "**Not a score, not a grade, not a band**"
# (§20.6). Nothing parses, compares, ranks or buckets it.
#
# ``uq_placement_result_per_test`` is declared here so the sqlite test schema
# carries the same guarantee the PG migration creates (BCMP-006/007 precedent).
# It is what makes "at most one row per test" a database fact rather than a
# handler convention: a second recording on the same test is refused by the
# aggregate's SCHEDULED guard first and by this constraint underneath.
#
# NO UPDATE AND NO DELETE PATH. The repository contract offers ``add`` and reads
# only. An override is recorded in ``admission_placement_level_overrides``
# *beside* this row and never rewrites ``recommended_level_id`` (§20.6), and
# §20.5 rule 3 keeps a recorded result forever whatever the Program flag later
# says. ``version`` exists because §20.6 tables it; no write path consumes it,
# and it is never exposed at the API boundary (ADR-028 P4).
metadata = MetaData()

admission_placement_results_table = Table(
    "admission_placement_results",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # FK anchor to ``admission_placement_tests.id``, UNIQUE — one result per
    # test. The applicant is two hops away (result -> test -> request) and is
    # copied at neither hop (R-4).
    Column("placement_test_id", String(36), nullable=False),
    # §20.6 — free text, nullable, String(2000).
    Column("raw_outcome", String(2000), nullable=True),
    # §20.6 — FK anchor to ``levels.id``, NOT NULL. "Recorded as a human
    # judgment, never computed." Required as an INPUT: there is no default
    # level, because a default would be derivation by another name.
    Column("recommended_level_id", String(36), nullable=False),
    # Ambient ICurrentUser identity + the moment of recording (both nullable
    # per §20.6).
    Column("recorded_by", String(100), nullable=True),
    Column("recorded_at", DateTime(timezone=True), nullable=True),
    # ConcurrencyToken (ADR-028 P4) — tabled by §20.6, unused by any write path.
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint("placement_test_id", name="uq_placement_result_per_test"),
)
