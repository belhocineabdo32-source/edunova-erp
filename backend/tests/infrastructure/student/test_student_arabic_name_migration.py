"""GO — EXECUTE — Student Arabic Name Fields migration (2026-08-20).

Verifies migration d4e5f6a7b8c9 performs upgrade -> downgrade -> re-upgrade
on SQLite: the two nullable Arabic columns appear on upgrade and are dropped
on downgrade, and the chain keeps exactly one head.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

NEW_REVISION = "d4e5f6a7b8c9"
PREV_REVISION = "c3d4e5f6a7b8"
AR_COLUMNS = {"first_name_ar", "last_name_ar"}


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _student_columns(db_path: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    cols = {c["name"] for c in inspect(engine).get_columns("students")}
    engine.dispose()
    return cols


def test_arabic_migration_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "student_arabic.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: columns absent before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert not (AR_COLUMNS & _student_columns(db_path))

    # Upgrade — columns added (nullable).
    command.upgrade(cfg, NEW_REVISION)
    cols = _student_columns(db_path)
    assert AR_COLUMNS <= cols

    # Downgrade — columns dropped.
    command.downgrade(cfg, PREV_REVISION)
    assert not (AR_COLUMNS & _student_columns(db_path))

    # Re-upgrade — columns restored.
    command.upgrade(cfg, NEW_REVISION)
    assert AR_COLUMNS <= _student_columns(db_path)


def test_arabic_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)
