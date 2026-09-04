"""ACT-18 - Admission contact attempts (b2c3d4e5f8a9).

Verifies migration b2c3d4e5f8a9 performs upgrade -> downgrade -> re-upgrade on
SQLite: ``admission_contact_attempts`` and its two indexes appear on upgrade
and are dropped on downgrade, and the chain keeps exactly one head.

Three properties are asserted beyond the shape, because ADR-033 §19.5 makes
them structural rather than incidental:

* the field set is **BR-105 and BR-109 exactly** - ADR-033:465 rules that "No
  field beyond BR-105/109 may be invented", so the column set is asserted for
  equality rather than containment;
* the table carries **no** ``version`` column - it is an append-only log, not
  an optimistically-locked aggregate; and
* the revision creates nothing that belongs to a later act - no
  ``admission_requests.next_follow_up_date`` (ACT-19's stored projection), no
  ``admission_management_decisions`` (ACT-21), and no reminder/task/overdue
  column of any kind (§19.6 keeps those terms forbidden).

Unlike a1b2c3d4e5f7 this revision touches no PostgreSQL enum, so its downgrade
is complete and reversible rather than partial. The ADR-028 additive-only rule
is satisfied trivially: one new table, no existing column altered.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

NEW_REVISION = "b2c3d4e5f8a9"
PREV_REVISION = "a1b2c3d4e5f7"
ATTEMPTS_TABLE = "admission_contact_attempts"

EXPECTED_COLUMNS = {
    "id",
    "tenant_id",
    "admission_request_id",
    "attempted_at",
    "attempted_by",
    "result",
    "notes",
    "next_follow_up_date",
}

EXPECTED_INDEXES = {
    "ix_admission_contact_attempts_tenant_id",
    "ix_admission_contact_attempts_admission_request_id",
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


def test_contact_attempts_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_contacts.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: the attempt log does not exist before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert ATTEMPTS_TABLE not in _tables(db_path)

    # Upgrade - table and both indexes created.
    command.upgrade(cfg, NEW_REVISION)
    assert ATTEMPTS_TABLE in _tables(db_path)
    assert _columns(db_path, ATTEMPTS_TABLE) == EXPECTED_COLUMNS
    assert EXPECTED_INDEXES <= _indexes(db_path, ATTEMPTS_TABLE)

    # Downgrade - table and indexes gone. No enum label is retained because
    # this revision creates no type, so the reversal is complete.
    command.downgrade(cfg, PREV_REVISION)
    assert ATTEMPTS_TABLE not in _tables(db_path)
    assert "admission_request_status_history" in _tables(db_path)

    # Re-upgrade - restored identically, proving the revision is re-runnable.
    command.upgrade(cfg, NEW_REVISION)
    assert ATTEMPTS_TABLE in _tables(db_path)
    assert _columns(db_path, ATTEMPTS_TABLE) == EXPECTED_COLUMNS
    assert EXPECTED_INDEXES <= _indexes(db_path, ATTEMPTS_TABLE)


def test_contact_attempts_has_no_version_column(tmp_path) -> None:
    """§19.5: the log is append-only. It is never updated, so it carries no
    optimistic-locking column - and no ``version`` can leak to the API."""
    db_path = (tmp_path / "admission_contacts_nover.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    assert "version" not in _columns(db_path, ATTEMPTS_TABLE)


def test_contact_attempts_nullability_matches_the_ratified_field_set(
    tmp_path,
) -> None:
    """ADR-033:465 fixes which columns are optional: ``attempted_by``,
    ``result``, ``notes`` and ``next_follow_up_date`` are nullable - a
    scheduled contact has no result yet, and a concluded one may need no
    further follow-up. Identity, tenant, parent and timestamp are always
    present."""
    db_path = (tmp_path / "admission_contacts_null.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    nullable = _nullable(db_path, ATTEMPTS_TABLE)
    assert nullable["attempted_by"] is True
    assert nullable["result"] is True
    assert nullable["notes"] is True
    assert nullable["next_follow_up_date"] is True
    assert nullable["tenant_id"] is False
    assert nullable["admission_request_id"] is False
    assert nullable["attempted_at"] is False


def test_the_revision_creates_nothing_belonging_to_a_later_act(tmp_path) -> None:
    """ACT-18 field 14 and the migration's own docstring: the follow-up date
    lives on the attempt only. ``admission_requests.next_follow_up_date`` is
    ACT-19's stored projection and ``admission_management_decisions`` is
    ACT-21's, so neither may appear at this revision - and no reminder, task,
    overdue or escalation column may appear at any revision (§19.6)."""
    db_path = (tmp_path / "admission_contacts_boundary.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    request_columns = _columns(db_path, "admission_requests")
    assert "next_follow_up_date" not in request_columns
    assert "admission_management_decisions" not in _tables(db_path)
    assert "ix_admission_requests_next_follow_up_date" not in _indexes(
        db_path, "admission_requests"
    )
    forbidden = ("reminder", "task", "overdue", "escalat")
    for column in request_columns | EXPECTED_COLUMNS:
        assert not any(term in column for term in forbidden), column


def test_existing_admission_rows_survive_the_upgrade(tmp_path) -> None:
    """ACT-18 field 11 / ADR-028: the revision is additive, so pre-existing
    requests and their status history are untouched and the new log starts
    empty - an attempt row only ever appears from a real contact command."""
    from sqlalchemy import text

    db_path = (tmp_path / "admission_contacts_legacy.sqlite").as_posix()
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
                    text(f"SELECT COUNT(*) FROM {ATTEMPTS_TABLE}")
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


def test_contact_attempts_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)


def test_contact_attempts_revision_follows_the_pipeline_history() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    revision = script.get_revision(NEW_REVISION)
    assert revision.down_revision == PREV_REVISION
