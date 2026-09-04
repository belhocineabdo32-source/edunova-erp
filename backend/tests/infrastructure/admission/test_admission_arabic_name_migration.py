"""ACT-04 - Admission Arabic name fields migration (e5f6a7b8c9d0).

Verifies migration e5f6a7b8c9d0 performs upgrade -> downgrade -> re-upgrade
on SQLite: the two nullable Arabic columns appear on ``admission_requests``
on upgrade and are dropped on downgrade, and the chain keeps exactly one
head (mirrors the Student precedent d4e5f6a7b8c9).
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

NEW_REVISION = "e5f6a7b8c9d0"
PREV_REVISION = "d4e5f6a7b8c9"
AR_COLUMNS = {"first_name_ar", "last_name_ar"}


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


def test_arabic_migration_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "admission_arabic.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: columns absent before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert not (AR_COLUMNS & _admission_columns(db_path))

    # Upgrade - columns added (nullable).
    command.upgrade(cfg, NEW_REVISION)
    assert AR_COLUMNS <= _admission_columns(db_path)

    # Downgrade - columns dropped.
    command.downgrade(cfg, PREV_REVISION)
    assert not (AR_COLUMNS & _admission_columns(db_path))

    # Re-upgrade - columns restored.
    command.upgrade(cfg, NEW_REVISION)
    assert AR_COLUMNS <= _admission_columns(db_path)


def test_arabic_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)
