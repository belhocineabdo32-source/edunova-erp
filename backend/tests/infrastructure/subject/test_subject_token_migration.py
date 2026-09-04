"""EDUNOVA Subject canonical token — migration chain test (RATIFIED 2026-08-19).

Verifies the additive migration ``n9f0b3d5e7c1`` on SQLite (the test
dialect; PostgreSQL semantics are identical):

* upgrade adds the nullable ``subjects.token`` column and backfills the
  RATIFIED canonical tokens (English -> ``EN``) for existing Subjects
  matched by canonical name;
* other Subjects (e.g. Mathematics) stay unresolved (NULL);
* downgrade removes the column; re-upgrade restores it and re-backfills;
* the chain keeps a single head (the known Books single-head test asserts
  a different historical revision and is intentionally untouched).
"""

from __future__ import annotations

import pathlib
import sqlite3

from alembic.config import Config
from alembic.script import ScriptDirectory

from alembic import command

NEW_REVISION = "n9f0b3d5e7c1"
PREV_REVISION = "m8d3e5f7a9b1"


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent
        / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _insert_subjects(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            INSERT INTO subjects
              (id, school_id, code, name, display_order, is_active,
               created_at, updated_at, tenant_id, version)
            VALUES
              ('s-eng', 'school-1', 'Eng', 'ENGLISH', 1, 1,
               '2026-01-01 00:00:00', '2026-01-01 00:00:00', 'school-1', 1),
              ('s-math', 'school-1', 'MATH', 'Mathematics', 2, 1,
               '2026-01-01 00:00:00', '2026-01-01 00:00:00', 'school-1', 1);
            """
        )
        conn.commit()
    finally:
        conn.close()


def _tokens(db_path: str) -> dict[str, str | None]:
    conn = sqlite3.connect(db_path)
    try:
        return {
            code: token
            for code, token in conn.execute(
                "SELECT code, token FROM subjects"
            )
        }
    finally:
        conn.close()


def test_subject_token_migration_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "subject_token.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Upgrade to the previous head (pre-token schema), then seed subjects.
    command.upgrade(cfg, PREV_REVISION)
    _insert_subjects(db_path)

    # Upgrade to head — token column added + EN backfilled.
    command.upgrade(cfg, NEW_REVISION)
    rows = _tokens(db_path)
    assert rows["Eng"] == "EN"  # RATIFIED canonical backfill
    assert rows["MATH"] is None  # unratified -> unresolved

    # Downgrade removes the column.
    command.downgrade(cfg, PREV_REVISION)
    conn = sqlite3.connect(db_path)
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(subjects)")}
    finally:
        conn.close()
    assert "token" not in cols

    # Re-upgrade restores the column and re-backfills.
    command.upgrade(cfg, NEW_REVISION)
    rows = _tokens(db_path)
    assert rows["Eng"] == "EN"
    assert rows["MATH"] is None


def test_subject_token_migration_is_single_head() -> None:
    # The chain keeps exactly ONE head — the latest certified migration
    # (Teacher Assignment Core added q1b2c3d4e5f6 on top of this revision).
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)
