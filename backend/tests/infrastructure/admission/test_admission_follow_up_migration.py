"""ACT-19 - Admission follow-up date (c3d4e5f6a9b1).

Verifies migration c3d4e5f6a9b1 performs upgrade -> downgrade -> re-upgrade on
SQLite: the nullable ``admission_requests.next_follow_up_date`` column and
``ix_admission_requests_next_follow_up_date`` appear on upgrade and are dropped
on downgrade, and the chain keeps exactly one head.

Four properties are asserted beyond the shape, because plan ACT-19 field 9 and
ADR-033 §19.5/§19.6 make them structural rather than incidental:

* the revision adds **exactly one column and exactly one index** - field 9 says
  "Additive column, nullable ... plus the follow-up index A1 §19.5 authorizes.
  **Nothing else**", so the column delta is asserted for equality;
* the column is **nullable with no server default** - a request with no
  follow-up date must be absent from the reception queue rather than defaulted
  into it (field 12);
* pre-existing requests survive with a NULL follow-up date - the ADR-028
  additive rule, and the reason nullable is mandatory; and
* no reminder, task, overdue or escalation column appears anywhere on the
  table (§19.6 keeps those terms forbidden; field 14 blocks the concepts).
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

NEW_REVISION = "c3d4e5f6a9b1"
PREV_REVISION = "b2c3d4e5f8a9"
TABLE = "admission_requests"
NEW_COLUMN = "next_follow_up_date"
NEW_INDEX = "ix_admission_requests_next_follow_up_date"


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


def _columns(db_path: str, table: str = TABLE) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {c["name"] for c in inspect(engine).get_columns(table)}
    finally:
        engine.dispose()


def _column(db_path: str, name: str, table: str = TABLE) -> dict:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        for c in inspect(engine).get_columns(table):
            if c["name"] == name:
                return c
        raise AssertionError(f"{table}.{name} not present")
    finally:
        engine.dispose()


def _indexes(db_path: str, table: str = TABLE) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    try:
        return {i["name"] for i in inspect(engine).get_indexes(table)}
    finally:
        engine.dispose()


def test_follow_up_date_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_follow_up.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: neither the column nor the index exists at ACT-18.
    command.upgrade(cfg, PREV_REVISION)
    assert NEW_COLUMN not in _columns(db_path)
    assert NEW_INDEX not in _indexes(db_path)

    # Upgrade - both appear.
    command.upgrade(cfg, NEW_REVISION)
    assert NEW_COLUMN in _columns(db_path)
    assert NEW_INDEX in _indexes(db_path)

    # Downgrade - both are dropped (fully reversible; no enum work).
    command.downgrade(cfg, PREV_REVISION)
    assert NEW_COLUMN not in _columns(db_path)
    assert NEW_INDEX not in _indexes(db_path)

    # Re-upgrade - both are restored.
    command.upgrade(cfg, NEW_REVISION)
    assert NEW_COLUMN in _columns(db_path)
    assert NEW_INDEX in _indexes(db_path)


def test_the_revision_adds_exactly_one_column_and_one_index(tmp_path) -> None:
    """Plan ACT-19 field 9: "Additive column, nullable ... plus the follow-up
    index A1 §19.5 authorizes. **Nothing else**." Asserted as an equality on
    the delta, not a containment, so a smuggled extra column fails here."""
    db_path = (tmp_path / "admission_follow_up_delta.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    before_columns = _columns(db_path)
    before_indexes = _indexes(db_path)
    before_tables = _tables(db_path)

    command.upgrade(cfg, NEW_REVISION)

    assert _columns(db_path) - before_columns == {NEW_COLUMN}
    assert _indexes(db_path) - before_indexes == {NEW_INDEX}
    # No table is created or dropped: this act is a column and an index.
    assert _tables(db_path) == before_tables


def test_the_column_is_nullable_with_no_default(tmp_path) -> None:
    """Field 12: "a request with no follow-up date is absent rather than
    defaulted into the queue". A NOT NULL column could not be added to a table
    with existing rows, and a server default would put every legacy row into
    someone's call list - so nullable and default-free are both load-bearing."""
    db_path = (tmp_path / "admission_follow_up_shape.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    column = _column(db_path, NEW_COLUMN)
    assert bool(column["nullable"]) is True
    assert column["default"] is None
    assert "DATE" in str(column["type"]).upper()


def test_existing_admission_rows_survive_with_a_null_follow_up(tmp_path) -> None:
    """ADR-028 additive-only: a request that predates the column keeps every
    value it had and gains a NULL follow-up date, which is what keeps it out of
    the reception queue. The downgrade leaves the row behind too."""
    db_path = (tmp_path / "admission_follow_up_legacy.sqlite").as_posix()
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
                    " 'prog-a', 'lvl-a', 'WAITING', 1, "
                    " '2026-01-01 12:00:00', '2026-01-01 12:00:00')"
                )
            )

        command.upgrade(cfg, NEW_REVISION)

        with engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT status, next_follow_up_date FROM "
                    "admission_requests WHERE id='legacy-1'"
                )
            ).one()
            assert row[0] == "WAITING"
            assert row[1] is None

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


def test_no_operations_center_column_appears(tmp_path) -> None:
    """Field 14 / §19.6: no automatic reminder, notification, escalation or
    overdue state, and no auto-defer or expiry column - the vocabulary stays
    forbidden and the concepts belong to the blocked Operations Center."""
    db_path = (tmp_path / "admission_follow_up_forbidden.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")
    command.upgrade(cfg, NEW_REVISION)

    forbidden = ("reminder", "task", "overdue", "escalat", "expir", "defer_at")
    for column in _columns(db_path):
        assert not any(term in column for term in forbidden), column
    # And no table arrived for one either.
    for table in _tables(db_path):
        assert "reminder" not in table and "escalat" not in table, table


def test_follow_up_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)


def test_follow_up_revision_follows_the_contact_attempts() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    revision = script.get_revision(NEW_REVISION)
    assert revision.down_revision == PREV_REVISION
