"""ACT-17 - Admission pipeline states and status history (a1b2c3d4e5f7).

Verifies migration a1b2c3d4e5f7 performs upgrade -> downgrade -> re-upgrade on
SQLite: ``admission_request_status_history`` and its two indexes appear on
upgrade and are dropped on downgrade, and the chain keeps exactly one head.

Two properties are asserted beyond the shape, because ADR-033 §19.5 makes them
structural rather than incidental:

* the table carries **no** ``version`` column - it is an append-only log, not
  an optimistically-locked aggregate, so there is nothing to lock; and
* the six new enum labels are added only on PostgreSQL. SQLite stores the
  status as text, so the state widening needs no DDL there at all, which is why
  this test can exercise the whole revision without a live PG server.

The ADR-028 additive-only rule is satisfied trivially here: the revision adds a
new table and new enum labels and alters no existing column.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

NEW_REVISION = "a1b2c3d4e5f7"
PREV_REVISION = "f6a7b8c9d0e1"
HISTORY_TABLE = "admission_request_status_history"

EXPECTED_COLUMNS = {
    "id",
    "tenant_id",
    "admission_request_id",
    "from_status",
    "to_status",
    "changed_by",
    "changed_at",
    "reason",
}

EXPECTED_INDEXES = {
    "ix_admission_request_status_history_tenant_id",
    "ix_admission_request_status_history_admission_request_id",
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


def test_status_history_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_status_history.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: the log does not exist before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert HISTORY_TABLE not in _tables(db_path)

    # Upgrade - table and both indexes created.
    command.upgrade(cfg, NEW_REVISION)
    assert HISTORY_TABLE in _tables(db_path)
    assert _columns(db_path, HISTORY_TABLE) == EXPECTED_COLUMNS
    assert EXPECTED_INDEXES <= _indexes(db_path, HISTORY_TABLE)

    # Downgrade - table and indexes gone. The six enum labels are deliberately
    # retained on PostgreSQL (no DROP VALUE); on SQLite there is nothing to
    # retain, so the downgrade is complete here.
    command.downgrade(cfg, PREV_REVISION)
    assert HISTORY_TABLE not in _tables(db_path)

    # Re-upgrade - restored identically, proving the revision is re-runnable.
    command.upgrade(cfg, NEW_REVISION)
    assert HISTORY_TABLE in _tables(db_path)
    assert _columns(db_path, HISTORY_TABLE) == EXPECTED_COLUMNS
    assert EXPECTED_INDEXES <= _indexes(db_path, HISTORY_TABLE)


def test_status_history_has_no_version_column(tmp_path) -> None:
    """§19.5: the log is append-only. It is never updated, so it carries no
    optimistic-locking column - and no ``version`` can leak to the API."""
    db_path = (tmp_path / "admission_status_history_nover.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    assert "version" not in _columns(db_path, HISTORY_TABLE)


def test_status_history_nullability_matches_the_log_contract(tmp_path) -> None:
    """``from_status`` is nullable so a future first-touch row can record an
    origin-less entry; ``changed_by`` is nullable because a system-driven
    transition has no human actor; ``reason`` is optional on every edge. The
    identity, tenant, target state and timestamp are always present."""
    db_path = (tmp_path / "admission_status_history_null.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)
    nullable = _nullable(db_path, HISTORY_TABLE)
    assert nullable["from_status"] is True
    assert nullable["changed_by"] is True
    assert nullable["reason"] is True
    assert nullable["tenant_id"] is False
    assert nullable["admission_request_id"] is False
    assert nullable["to_status"] is False
    assert nullable["changed_at"] is False


def test_existing_admission_rows_survive_the_upgrade(tmp_path) -> None:
    """ACT-17 field 11: a row written under the three-state model must still be
    readable afterwards. The live dataset is one ``CANCELLED`` request, so the
    upgrade is run *around* pre-existing rows rather than on an empty schema."""
    from sqlalchemy import text

    db_path = (tmp_path / "admission_status_history_legacy.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, PREV_REVISION)

    engine = create_engine(f"sqlite:///{db_path}")
    try:
        with engine.begin() as conn:
            for row_id, status in (
                ("legacy-new", "NEW"),
                ("legacy-enrolled", "ENROLLED"),
                ("legacy-cancelled", "CANCELLED"),
            ):
                conn.execute(
                    text(
                        "INSERT INTO admission_requests "
                        "(id, tenant_id, first_name, last_name, program_id, "
                        " level_id, status, version, created_at, updated_at) "
                        "VALUES (:id, 'tenant-a', 'Legacy', 'Row', 'prog-a', "
                        " 'lvl-a', :status, 1, '2026-01-01 12:00:00', "
                        " '2026-01-01 12:00:00')"
                    ),
                    {"id": row_id, "status": status},
                )

        command.upgrade(cfg, NEW_REVISION)

        with engine.connect() as conn:
            rows = dict(
                conn.execute(
                    text("SELECT id, status FROM admission_requests ORDER BY id")
                ).all()
            )
        assert rows == {
            "legacy-cancelled": "CANCELLED",
            "legacy-enrolled": "ENROLLED",
            "legacy-new": "NEW",
        }

        # The upgrade wrote no history rows for pre-existing requests: the log
        # starts empty and is only ever appended to by a real transition.
        with engine.connect() as conn:
            assert (
                conn.execute(
                    text(f"SELECT COUNT(*) FROM {HISTORY_TABLE}")
                ).scalar()
                == 0
            )

        # And the downgrade leaves those rows untouched too.
        command.downgrade(cfg, PREV_REVISION)
        with engine.connect() as conn:
            assert (
                conn.execute(
                    text("SELECT COUNT(*) FROM admission_requests")
                ).scalar()
                == 3
            )
    finally:
        engine.dispose()


def test_status_history_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)


def test_status_history_revision_follows_the_enrollment_reference() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    revision = script.get_revision(NEW_REVISION)
    assert revision.down_revision == PREV_REVISION
