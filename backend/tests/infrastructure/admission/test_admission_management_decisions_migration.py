"""ACT-21 - Admission management decisions (d4e5f6a7b2c3).

Verifies migration d4e5f6a7b2c3 performs upgrade -> downgrade -> re-upgrade on
SQLite: ``admission_management_decisions`` and its two indexes appear on upgrade
and are dropped on downgrade, and the chain keeps exactly one head.

Four properties are asserted beyond the shape, because ADR-033 §19.5/§19.8 make
them structural rather than incidental:

* the field set is **§19.5 exactly** - the column set is asserted for equality
  rather than containment, so no field can be quietly invented later;
* the table carries **no** ``version`` column - it is an append-only record, not
  an optimistically-locked aggregate (the §11 leaf precedent);
* the demand context (``program_id`` / ``level_id`` / ``pending_demand_count``)
  is stored as the decision's **own inputs** and there is **no**
  ``recommendation_id`` column, because §19.8 refuses the recommendation table
  a foreign key would point at (plan ACT-21 field 13); and
* the revision creates nothing that belongs to another act - no recommendation
  table (ACT-20), no ``group_id`` or placement column (§19.8), no
  approval/queue/task/reminder/overdue/escalation column of any kind (§19.6
  keeps those terms forbidden), and no change to ``admission_requests``.

Like b2c3d4e5f8a9 and unlike a1b2c3d4e5f7 this revision touches no PostgreSQL
enum - §19.5's DDL list authorizes exactly one enum change (extending
``admissionstatus``, already spent by ACT-17), so ``decision`` is a VARCHAR and
this downgrade is complete and reversible rather than partial. The ADR-028
additive-only rule is satisfied trivially: one new table, no existing column
altered.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

NEW_REVISION = "d4e5f6a7b2c3"
PREV_REVISION = "c3d4e5f6a9b1"
DECISIONS_TABLE = "admission_management_decisions"

EXPECTED_COLUMNS = {
    "id",
    "tenant_id",
    "admission_request_id",
    "decision",
    "decided_by",
    "decided_at",
    "rationale",
    "program_id",
    "level_id",
    "pending_demand_count",
}

EXPECTED_INDEXES = {
    "ix_admission_management_decisions_tenant_id",
    "ix_admission_management_decisions_admission_request_id",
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


def test_management_decisions_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_decisions.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: the decision record does not exist before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert DECISIONS_TABLE not in _tables(db_path)

    # Upgrade - table and both indexes created.
    command.upgrade(cfg, NEW_REVISION)
    assert DECISIONS_TABLE in _tables(db_path)
    assert _columns(db_path, DECISIONS_TABLE) == EXPECTED_COLUMNS
    assert EXPECTED_INDEXES <= _indexes(db_path, DECISIONS_TABLE)

    # Downgrade - table and indexes gone. No enum label is retained because
    # this revision creates no type, so the reversal is complete.
    command.downgrade(cfg, PREV_REVISION)
    assert DECISIONS_TABLE not in _tables(db_path)
    assert "admission_contact_attempts" in _tables(db_path)
    assert "admission_request_status_history" in _tables(db_path)

    # Re-upgrade - restored identically, proving the revision is re-runnable.
    command.upgrade(cfg, NEW_REVISION)
    assert DECISIONS_TABLE in _tables(db_path)
    assert _columns(db_path, DECISIONS_TABLE) == EXPECTED_COLUMNS
    assert EXPECTED_INDEXES <= _indexes(db_path, DECISIONS_TABLE)


def test_management_decisions_has_no_version_column(tmp_path) -> None:
    """§19.5 / §11 leaf precedent: the record is append-only. A superseded
    decision is a NEW row, never an edit, so the table needs no
    optimistic-locking column - and no ``version`` can leak to the API."""
    db_path = (tmp_path / "admission_decisions_nover.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    assert "version" not in _columns(db_path, DECISIONS_TABLE)


def test_management_decisions_nullability_matches_the_ratified_field_set(
    tmp_path,
) -> None:
    """§19.5 fixes which columns are optional: only ``decided_by`` (the
    capture-only actor identity) and ``rationale`` (free text) are nullable.

    The demand context is NOT nullable: a decision that does not record which
    program/level it answered, or how large the pending pool was when it was
    taken, is not the §19.5 record - it is a decision without its inputs."""
    db_path = (tmp_path / "admission_decisions_null.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    nullable = _nullable(db_path, DECISIONS_TABLE)
    assert nullable["decided_by"] is True
    assert nullable["rationale"] is True
    assert nullable["tenant_id"] is False
    assert nullable["admission_request_id"] is False
    assert nullable["decision"] is False
    assert nullable["decided_at"] is False
    assert nullable["program_id"] is False
    assert nullable["level_id"] is False
    assert nullable["pending_demand_count"] is False


def test_there_is_no_recommendation_foreign_key(tmp_path) -> None:
    """Plan ACT-21 field 13 / §19.8: the demand context is recorded as the
    decision's own inputs, not as a pointer into a recommendation table.

    §19.8 refuses that table, so a ``recommendation_id`` column would either
    dangle or force the refused table into existence. ``pending_demand_count``
    is a point-in-time snapshot instead - a count, carrying no threshold, label
    or advice, which is what keeps ACT-20 blocked."""
    db_path = (tmp_path / "admission_decisions_norec.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    columns = _columns(db_path, DECISIONS_TABLE)
    assert "recommendation_id" not in columns
    assert "recommendation" not in columns
    # The context that IS recorded, as plain columns of this row.
    assert {"program_id", "level_id", "pending_demand_count"} <= columns
    # And no table exists for a recommendation to live in.
    tables = _tables(db_path)
    assert "admission_demand_recommendations" not in tables
    assert not any("recommendation" in table for table in tables), tables


def test_the_revision_creates_nothing_belonging_to_another_act(tmp_path) -> None:
    """ACT-21 field 14: the record is inert and self-contained.

    No recommendation table (ACT-20 owns demand aggregation and is still
    blocked), no ``group_id`` or placement column (§19.8 - the decision executes
    nothing, so it points at no group it did not create), no
    approval/queue/task/reminder/overdue/escalation column (§19.6 keeps that
    vocabulary forbidden, and an approval queue is GOV-07's), and no change to
    ``admission_requests`` - §19.3 gives the decision no lifecycle state, so the
    request gains no column and no status here."""
    db_path = (tmp_path / "admission_decisions_boundary.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    request_columns_before = _columns(db_path, "admission_requests")

    command.upgrade(cfg, NEW_REVISION)
    request_columns_after = _columns(db_path, "admission_requests")

    # The request table is untouched by this revision.
    assert request_columns_after == request_columns_before

    decision_columns = _columns(db_path, DECISIONS_TABLE)
    assert "group_id" not in decision_columns
    assert "enrollment_id" not in decision_columns
    assert "status" not in decision_columns
    forbidden = (
        "approv",
        "queue",
        "task",
        "reminder",
        "overdue",
        "escalat",
        "expir",
        "defer_until",
        "applied",
        "executed",
    )
    for column in decision_columns:
        assert not any(term in column for term in forbidden), column


def test_existing_admission_rows_survive_the_upgrade(tmp_path) -> None:
    """ACT-21 field 11 / ADR-028: the revision is additive, so pre-existing
    requests are untouched and the new record starts empty - a decision row only
    ever appears from a real ``RecordManagementDecision`` command."""
    from sqlalchemy import text

    db_path = (tmp_path / "admission_decisions_legacy.sqlite").as_posix()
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
            assert (
                conn.execute(
                    text(f"SELECT COUNT(*) FROM {DECISIONS_TABLE}")
                ).scalar()
                == 0
            )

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


def test_management_decisions_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    # Chain head moved by ACT-26 (``a7b8c9d0e1f2``) and then ACT-27
    # (``b8c9d0e1f2a3``). This revision is no longer the head; what this test
    # still guards is the single-head invariant, which every act must preserve.
    assert heads == ["x1y2z3a4b5c6"]  # chain head moved by I-002 (lesson entitlements)


def test_management_decisions_revision_follows_the_follow_up_projection() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    revision = script.get_revision(NEW_REVISION)
    assert revision.down_revision == PREV_REVISION
