"""ACT-24 — Admission placement tables (f6a7b8c4d5e6).

Verifies migration f6a7b8c4d5e6 performs upgrade -> downgrade -> re-upgrade on
SQLite: the three ``admission_placement_*`` tables and their three indexes appear
on upgrade and are dropped on downgrade, and the chain keeps exactly one head.

Six properties are asserted beyond the shape, because ADR-033 §20.6 (Amendment
A2) makes them structural rather than incidental:

* each field set is **§20.6 exactly** — 11 / 10 / 8 columns, asserted for
  equality rather than containment, so no field can be quietly invented later;
* the overrides table carries **no** ``version`` column — it is an append-only
  record, not an optimistically-locked aggregate (the §11 leaf precedent);
* ``uq_placement_result_per_test`` exists, making "at most one result per test" a
  database fact rather than a handler convention;
* **no derivation column exists anywhere** — no score, band, grade, mark,
  threshold, weight, percentage or pass/fail column, and no mapping table
  (§20.6: "no derivation logic may be written"; plan ACT-24 field 12);
* the revision creates nothing belonging to another act — no fee/price/amount
  column (CR-A6 is blocked by GOV-09), no retake table or flag (§20.10 item 1),
  no enrollment or group column (E-1 / field 12), and no change to
  ``admission_requests`` (§20.7 — placement is a precondition, not a state); and
* ``tenant_id`` is NOT NULL on all three from this, their first migration (TI-1).

Unlike ``a1b2c3d4e5f7`` this revision creates a **new** PostgreSQL type rather
than extending one, so no ``autocommit_block`` is involved and the downgrade is
complete: ``placementteststatus`` is dropped, not left behind. SQLite compiles
the column to VARCHAR, which is what lets this suite run here at all.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

NEW_REVISION = "f6a7b8c4d5e6"
PREV_REVISION = "e5f6a7b8c3d4"

TESTS_TABLE = "admission_placement_tests"
RESULTS_TABLE = "admission_placement_results"
OVERRIDES_TABLE = "admission_placement_level_overrides"
ALL_TABLES = (TESTS_TABLE, RESULTS_TABLE, OVERRIDES_TABLE)

# §20.6 item 2 — eleven columns.
EXPECTED_TEST_COLUMNS = {
    "id",
    "tenant_id",
    "admission_request_id",
    "program_id",
    "requires_flag_at_scheduling",
    "status",
    "scheduled_date",
    "version",
    "created_at",
    "updated_at",
    "created_by",
}

# §20.6 item 3 — ten columns.
EXPECTED_RESULT_COLUMNS = {
    "id",
    "tenant_id",
    "placement_test_id",
    "raw_outcome",
    "recommended_level_id",
    "recorded_by",
    "recorded_at",
    "version",
    "created_at",
    "updated_at",
}

# §20.6 item 4 — eight columns, and no ``version``.
EXPECTED_OVERRIDE_COLUMNS = {
    "id",
    "tenant_id",
    "placement_result_id",
    "overridden_to_level_id",
    "reason",
    "decided_by",
    "decided_at",
    "created_at",
}

EXPECTED_INDEXES = {
    TESTS_TABLE: {"ix_admission_placement_tests_tenant_request"},
    RESULTS_TABLE: {"ix_admission_placement_results_tenant_test"},
    OVERRIDES_TABLE: {"ix_admission_placement_level_overrides_tenant_result"},
}


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _tables(db_path: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def _columns(db_path: str, table: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {c["name"] for c in inspect(engine).get_columns(table)}
    finally:
        engine.dispose()


def _nullable(db_path: str, table: str) -> dict[str, bool]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {
            c["name"]: bool(c["nullable"])
            for c in inspect(engine).get_columns(table)
        }
    finally:
        engine.dispose()


def _indexes(db_path: str, table: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {i["name"] for i in inspect(engine).get_indexes(table)}
    finally:
        engine.dispose()


def _unique_constraints(db_path: str, table: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {
            c["name"]
            for c in inspect(engine).get_unique_constraints(table)
            if c["name"]
        }
    finally:
        engine.dispose()


def _assert_full_shape(db_path: str) -> None:
    tables = _tables(db_path)
    for table in ALL_TABLES:
        assert table in tables, table
        assert EXPECTED_INDEXES[table] <= _indexes(db_path, table)
    assert _columns(db_path, TESTS_TABLE) == EXPECTED_TEST_COLUMNS
    assert _columns(db_path, RESULTS_TABLE) == EXPECTED_RESULT_COLUMNS
    assert _columns(db_path, OVERRIDES_TABLE) == EXPECTED_OVERRIDE_COLUMNS


def test_placement_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_placement.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: none of the three tables exists before this revision.
    command.upgrade(cfg, PREV_REVISION)
    tables_before = _tables(db_path)
    for table in ALL_TABLES:
        assert table not in tables_before

    # Upgrade — three tables, three index sets, the exact column sets.
    command.upgrade(cfg, NEW_REVISION)
    _assert_full_shape(db_path)

    # Downgrade — all three gone, and the tables of earlier acts survive. The
    # reversal is complete: the enum is a type this revision created, so PG drops
    # it (sqlite never had one).
    command.downgrade(cfg, PREV_REVISION)
    tables_after = _tables(db_path)
    for table in ALL_TABLES:
        assert table not in tables_after
    assert "admission_requests" in tables_after
    assert "admission_management_decisions" in tables_after
    assert "admission_contact_attempts" in tables_after

    # Re-upgrade — restored identically, proving the revision is re-runnable.
    command.upgrade(cfg, NEW_REVISION)
    _assert_full_shape(db_path)


def test_at_most_one_result_per_test_is_a_database_fact(tmp_path) -> None:
    """§20.6 item 3 — ``uq_placement_result_per_test``.

    The constraint is why ``get_by_test`` returns an entity rather than a list and
    why no code anywhere picks a "latest" result. It is created by this revision
    on PG and declared inline on the core table for sqlite, so both schemas carry
    the same guarantee."""
    db_path = (tmp_path / "admission_placement_uq.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    assert "uq_placement_result_per_test" in _unique_constraints(
        db_path, RESULTS_TABLE
    )


def test_the_overrides_table_has_no_version_column(tmp_path) -> None:
    """§20.6 / §11 leaf precedent: the override trail is append-only. "**No
    UPDATE and no DELETE path may exist at any layer**", so there is no write for
    an optimistic-locking column to guard — and no ``version`` can leak to the
    API. A second override is a NEW row, never an edit of the first."""
    db_path = (tmp_path / "admission_placement_nover.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    assert "version" not in _columns(db_path, OVERRIDES_TABLE)


def test_tenant_id_is_not_null_on_all_three_from_the_first_migration(
    tmp_path,
) -> None:
    """TI-1 / ADR-028 §9: a placement row without a tenant is unscopeable, and
    backfilling one later is the failure mode the rule exists to prevent."""
    db_path = (tmp_path / "admission_placement_tenant.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    for table in ALL_TABLES:
        assert _nullable(db_path, table)["tenant_id"] is False, table


def test_nullability_matches_the_ratified_field_sets(tmp_path) -> None:
    """§20.6 fixes which columns are optional.

    ``recommended_level_id`` is NOT NULL and has no server default — "recorded as
    a human judgment, never computed", and a default level would be derivation by
    another name. ``scheduled_date`` IS nullable: a test may be recorded as
    required before a date is agreed, and no date is invented. ``reason`` is
    nullable: requiring a justification would invent an unratified rule."""
    db_path = (tmp_path / "admission_placement_null.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    tests = _nullable(db_path, TESTS_TABLE)
    assert tests["admission_request_id"] is False
    assert tests["program_id"] is False
    assert tests["requires_flag_at_scheduling"] is False
    assert tests["status"] is False
    assert tests["scheduled_date"] is True
    assert tests["created_by"] is True

    results = _nullable(db_path, RESULTS_TABLE)
    assert results["placement_test_id"] is False
    assert results["recommended_level_id"] is False
    assert results["raw_outcome"] is True
    assert results["recorded_by"] is True
    assert results["recorded_at"] is True

    overrides = _nullable(db_path, OVERRIDES_TABLE)
    assert overrides["placement_result_id"] is False
    assert overrides["overridden_to_level_id"] is False
    assert overrides["reason"] is True
    assert overrides["decided_by"] is True


def test_no_derivation_column_or_table_exists(tmp_path) -> None:
    """§20.6 and plan ACT-24 field 12, asserted against the schema itself.

    "``recommended_level_id`` is chosen by whoever records the result,
    ``raw_outcome`` is free text beside it, and **no derivation logic may be
    written** — not a band table, not a threshold constant, not a mapping
    function, not a default." A score or band column is where that logic would
    have to land first, so its absence is the load-bearing assertion; ACT-24
    field 15 names inventing scoring bands as inventing a forbidden business
    rule."""
    db_path = (tmp_path / "admission_placement_noderiv.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    forbidden = (
        "score",
        "band",
        "grade",
        "mark",
        "point",
        "percent",
        "threshold",
        "weight",
        "pass",
        "fail",
        "rank",
        "bucket",
        "mapping",
        "policy",
    )
    for table in ALL_TABLES:
        for column in _columns(db_path, table):
            assert not any(term in column for term in forbidden), (table, column)

    # And no table exists for a derivation rule to live in.
    tables = _tables(db_path)
    for term in ("placement_band", "placement_scoring", "placement_polic"):
        assert not any(term in table for table in tables), (term, tables)


def test_the_revision_creates_nothing_belonging_to_another_act(tmp_path) -> None:
    """ACT-24 field 14, asserted column by column.

    No fee, price or amount column — the 500 DA placement fee is CR-A6 and is
    blocked by GOV-09. No retake table, column or flag — §20.10 item 1 leaves
    retake semantics NOT_DECIDED and "permission by silence is not authorization
    to build a retake flow". No enrollment or group column — a result mutates no
    enrollment (field 12) and E-1 forbids Admission to write enrollment
    persistence. And no applicant field: the person is reached through
    ``admission_request_id`` and never copied (R-4, capture-only)."""
    db_path = (tmp_path / "admission_placement_boundary.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    forbidden = (
        "fee",
        "price",
        "amount",
        "currency",
        "paid",
        "invoice",
        "retake",
        "reschedul",
        "attempt_number",
        "enrollment",
        "group_id",
        "student_id",
        "first_name",
        "last_name",
        "phone",
        "guardian",
        "author",
        "category",
    )
    for table in ALL_TABLES:
        for column in _columns(db_path, table):
            assert not any(term in column for term in forbidden), (table, column)

    tables = _tables(db_path)
    assert not any("retake" in table for table in tables), tables


def test_admission_requests_is_untouched_by_this_revision(tmp_path) -> None:
    """§20.7: placement is a **precondition of a transition, not a state**.

    So the request gains no column and no status here, ``WAITING_PLACEMENT``
    stays exactly as ACT-17 shipped it, and the gate itself is ACT-25's — a
    precondition on the existing ``Confirm`` command, with no new state and no new
    edge."""
    db_path = (tmp_path / "admission_placement_requests.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    before = _columns(db_path, "admission_requests")

    command.upgrade(cfg, NEW_REVISION)
    after = _columns(db_path, "admission_requests")

    assert after == before


def test_existing_rows_survive_and_the_new_tables_start_empty(tmp_path) -> None:
    """ACT-24 field 11 / ADR-028: the revision is additive, so pre-existing
    requests are untouched and a placement row only ever appears from a real
    ``SchedulePlacementTest`` command — nothing is backfilled, least of all a
    recommended level."""
    from sqlalchemy import text

    db_path = (tmp_path / "admission_placement_legacy.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO admission_requests "
                    "(id, tenant_id, first_name, last_name, program_id, "
                    " level_id, status, version, created_at, updated_at) "
                    "VALUES ('legacy-1', 'tenant-a', 'Legacy', 'Row', "
                    " 'prog-a', 'lvl-a', 'CANCELLED', 1, "
                    " '2026-01-01 12:00:00', '2026-01-01 12:00:00')"
                )
            )

        command.upgrade(cfg, NEW_REVISION)

        with engine.connect() as conn:
            assert (
                conn.execute(
                    text("SELECT status FROM admission_requests WHERE id='legacy-1'")
                ).scalar()
                == "CANCELLED"
            )
            for table in ALL_TABLES:
                assert (
                    conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar() == 0
                ), table

        # And the downgrade leaves the request row untouched too.
        command.downgrade(cfg, PREV_REVISION)
        with engine.connect() as conn:
            assert (
                conn.execute(
                    text("SELECT COUNT(*) FROM admission_requests")
                ).scalar()
                == 1
            )
    finally:
        engine.dispose()


def test_placement_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    # Chain head moved on twice since: ACT-26 (``a7b8c9d0e1f2`` — guardians
    # + student_guardians) and then ACT-27 (``b8c9d0e1f2a3`` — the nullable
    # identity-only ``admission_requests.guardian_id``). This revision is no
    # longer the tip; it remains ACT-26's single parent, and what this test
    # still guards is the single-head invariant every act must preserve.
    assert heads == ["x1y2z3a4b5c6"]  # chain head moved by I-002 (lesson entitlements)
    assert script.get_revision("a7b8c9d0e1f2").down_revision == NEW_REVISION


def test_placement_revision_follows_the_program_placement_flag() -> None:
    """ACT-23 (``e5f6a7b8c3d4``) shipped §20.6 item 1,
    ``programs.requires_placement_test``. This revision is items 2-4 and is not
    permitted to touch item 1 again."""
    script = ScriptDirectory.from_config(_config("sqlite://"))
    revision = script.get_revision(NEW_REVISION)
    assert revision.down_revision == PREV_REVISION
