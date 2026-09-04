"""EDUNOVA Registration UX-01 D1 — admission Subject migration test
(RATIFIED 2026-08-19).

Verifies ``o7a5f3d1c9e2`` on SQLite (test dialect; PostgreSQL semantics
identical):

* upgrade adds the nullable ``admission_requests.subject_id``;
* **no backfill** — a historical request stays NULL (no invented Subject);
* downgrade removes the column; re-upgrade restores it;
* the chain keeps a single head (the known Books single-head test asserts
  a different historical revision and is intentionally untouched).
"""

from __future__ import annotations

import pathlib
import sqlite3

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

NEW_REVISION = "o7a5f3d1c9e2"
PREV_REVISION = "n9f0b3d5e7c1"


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent
        / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _insert_historical_request(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            INSERT INTO admission_requests
              (id, tenant_id, first_name, last_name, program_id, level_id,
               status, version, created_at, updated_at)
            VALUES ('ar-hist', 'school-1', 'Ada', 'Lovelace', 'prog-1',
                    'lvl-1', 'NEW', 1, '2026-01-01 00:00:00',
                    '2026-01-01 00:00:00')
            """
        )
        conn.commit()
    finally:
        conn.close()


def _subject_ids(db_path: str) -> dict[str, str | None]:
    conn = sqlite3.connect(db_path)
    try:
        return {
            rid: s
            for rid, s in conn.execute(
                "SELECT id, subject_id FROM admission_requests"
            )
        }
    finally:
        conn.close()


def test_admission_subject_migration_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_subject.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Upgrade to the previous head (pre-D1), then seed a historical request.
    command.upgrade(cfg, PREV_REVISION)
    _insert_historical_request(db_path)

    # Upgrade to head — column added, NO fabricated backfill.
    command.upgrade(cfg, NEW_REVISION)
    rows = _subject_ids(db_path)
    assert rows["ar-hist"] is None  # historical Subject preserved unresolved

    # Downgrade removes the column.
    command.downgrade(cfg, PREV_REVISION)
    conn = sqlite3.connect(db_path)
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(admission_requests)")}
    finally:
        conn.close()
    assert "subject_id" not in cols

    # Re-upgrade restores the column (still no backfill).
    command.upgrade(cfg, NEW_REVISION)
    rows = _subject_ids(db_path)
    assert rows["ar-hist"] is None


def test_admission_subject_migration_is_single_head() -> None:
    # The chain keeps exactly ONE head — the latest certified migration
    # (FNF historical-reference re-parenting added r1f3a5b7c9d2 on top).
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)
