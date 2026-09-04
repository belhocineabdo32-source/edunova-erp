"""Teacher Assignment Core — migration test (RATIFIED 2026-08-20).

Verifies ``q1b2c3d4e5f6`` on SQLite (test dialect):
* upgrade creates ``teacher_subject_capability`` + ``group_teacher_assignment``;
* downgrade drops them; re-upgrade recreates them;
* the chain keeps a single head (Books single-head test asserts an older
  historical revision and is intentionally untouched).
"""

from __future__ import annotations

import pathlib
import sqlite3

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

NEW_REVISION = "q1b2c3d4e5f6"
PREV_REVISION = "o7a5f3d1c9e2"

EXPECTED_TABLES = {"teacher_subject_capability", "group_teacher_assignment"}


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent
        / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _tables(db_path: str) -> set[str]:
    conn = sqlite3.connect(db_path)
    try:
        return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        conn.close()


def test_teacher_assignment_migration_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "teacher_assignment.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    command.upgrade(cfg, PREV_REVISION)
    assert EXPECTED_TABLES.isdisjoint(_tables(db_path))

    command.upgrade(cfg, NEW_REVISION)
    assert EXPECTED_TABLES <= _tables(db_path)

    command.downgrade(cfg, PREV_REVISION)
    assert EXPECTED_TABLES.isdisjoint(_tables(db_path))

    command.upgrade(cfg, NEW_REVISION)
    assert EXPECTED_TABLES <= _tables(db_path)


def test_teacher_assignment_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)
