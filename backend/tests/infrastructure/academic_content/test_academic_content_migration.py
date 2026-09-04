"""EDUNOVA MAS Academic Content KB — migration + single-head test.

Builds the full chain on SQLite (PostgreSQL semantics identical) and verifies
the ten KB tables are created by ``s2a1b2c3d4e5`` and dropped on downgrade,
and that the chain keeps exactly one head.
"""
from __future__ import annotations

import pathlib

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

NEW_REVISION = "d4e5f6a7b8c9"
PREV_REVISION = "r1f3a5b7c9d2"

KB_TABLES = [
    "academic_mas_level",
    "academic_age_group",
    "academic_book_level",
    "academic_unit",
    "academic_lesson",
    "academic_skill",
    "academic_learning_objective",
    "academic_assessment_section",
    "academic_assessment_plan",
    "academic_assessment_mapping",
]


def _config(database_url: str) -> Config:
    repo_ini = str(
        pathlib.Path(__file__).resolve().parent.parent.parent.parent / "alembic.ini"
    )
    cfg = Config(repo_ini)
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def _table_names(db_path: str) -> set[str]:
    engine = create_engine(f"sqlite:///{db_path}")
    return set(inspect(engine).get_table_names())


def test_academic_content_migration_upgrade_downgrade_reupgrade(tmp_path) -> None:
    db_path = (tmp_path / "kb_migration.sqlite").as_posix()
    cfg = _config(f"sqlite:///{db_path}")

    # Pre-condition: KB tables do not exist before this revision.
    command.upgrade(cfg, PREV_REVISION)
    assert not (set(KB_TABLES) & _table_names(db_path))

    # Upgrade — all ten KB tables created.
    command.upgrade(cfg, NEW_REVISION)
    names = _table_names(db_path)
    for t in KB_TABLES:
        assert t in names, f"missing KB table {t}"

    # Downgrade — all ten KB tables dropped (no orphan).
    command.downgrade(cfg, PREV_REVISION)
    assert not (set(KB_TABLES) & _table_names(db_path))

    # Re-upgrade — idempotent recreation.
    command.upgrade(cfg, NEW_REVISION)
    names = _table_names(db_path)
    for t in KB_TABLES:
        assert t in names, f"missing KB table {t} after re-upgrade"


def test_academic_content_migration_is_single_head() -> None:
    script = ScriptDirectory.from_config(_config("sqlite://"))
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads == ["b8c9d0e1f2a3"]  # chain head moved by ACT-27 (admission guardian reference)
