from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from sqlalchemy import create_engine, inspect

from alembic import command

BACKEND_ROOT = Path(__file__).resolve().parents[3]
IDENTITY_TABLES = {
    "identity_users",
    "identity_credentials",
    "identity_roles",
    "identity_role_permissions",
    "identity_role_assignments",
    "identity_sessions",
}


def test_identity_migration_upgrade_downgrade_and_idempotency(tmp_path):
    database_url = f"sqlite:///{(tmp_path / 'identity.sqlite').as_posix()}"
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)

    command.upgrade(config, "head")
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    assert IDENTITY_TABLES <= set(inspect(engine).get_table_names())

    command.downgrade(config, "ff5db1e83255")

    tables = set(inspect(engine).get_table_names())
    assert IDENTITY_TABLES.isdisjoint(tables)
    assert "users" in tables
    engine.dispose()
