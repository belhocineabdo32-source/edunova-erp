"""ACT-05 - Admission enrollment reference migration (f6a7b8c9d0e1).

Verifies migration f6a7b8c9d0e1 performs upgrade -> downgrade -> re-upgrade
on SQLite: the nullable ``enrollment_id`` column appears on
``admission_requests`` on upgrade and is dropped on downgrade, and the
chain keeps exactly one head.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

NEW_REVISION = "f6a7b8c9d0e1"
PREV_REVISION = "e5f6a7b8c9d0"
NEW_COLUMN = "enrollment_id"


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _admission_columns(db_path: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    cols = {c["name"] for c in inspect(engine).get_columns("admission_requests")}
    engine.dispose()
    return cols


def test_enrollment_reference_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_enr_ref.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: column absent before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert NEW_COLUMN not in _admission_columns(db_path)

    # Upgrade - column added (nullable).
    command.upgrade(cfg, NEW_REVISION)
    assert NEW_COLUMN in _admission_columns(db_path)

    # Downgrade - column dropped.
    command.downgrade(cfg, PREV_REVISION)
    assert NEW_COLUMN not in _admission_columns(db_path)

    # Re-upgrade - column restored.
    command.upgrade(cfg, NEW_REVISION)
    assert NEW_COLUMN in _admission_columns(db_path)


def test_enrollment_reference_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)
