import configparser
import logging
import os
from logging.config import fileConfig
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy import pool

from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

logger = logging.getLogger("alembic.env")

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
from app.db.base import Base  # noqa: E402

target_metadata = Base.metadata
# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def _assert_no_ini_url() -> None:
    """Reject an effective file-level ``sqlalchemy.url``.

    A URL in ``alembic.ini`` must not silently become the runtime database
    target. The file is parsed with ``configparser.RawConfigParser`` so INI
    sections and comments are handled correctly and malformed or duplicate
    entries fail safely.

    A programmatic ``config.set_main_option("sqlalchemy.url", ...)`` value is
    held in Alembic's in-memory config, not in the file on disk. Reading the
    file therefore distinguishes a programmatic override from a file value;
    the programmatic value remains supported when the file has no active URL.
    """
    path = config.config_file_name
    if not path:
        return
    try:
        text = Path(path).read_text(encoding="utf-8")
        parser = configparser.RawConfigParser()
        parser.read_string(text, source=str(path))
        section = config.config_ini_section
        has_url = parser.has_option(section, "sqlalchemy.url")
        url = (
            parser.get(section, "sqlalchemy.url", fallback="")
            if has_url
            else ""
        )
    except (OSError, UnicodeError, configparser.Error):
        # Do not chain the parser/OS error: its message may contain the
        # offending line, which could include a database URL or credential.
        raise RuntimeError(
            "Unable to read or parse the Alembic configuration file; "
            "refusing to guess a database target."
        ) from None
    if url.strip():
        raise RuntimeError(
            "backend/alembic.ini must not contain sqlalchemy.url; supply "
            "the URL via the Alembic Config API or DATABASE_URL."
        )


def _database_url() -> str:
    """Resolve the database URL without ever logging it.

    Precedence:
      1. an explicitly supplied, programmatic Alembic Config URL
         (``config.set_main_option("sqlalchemy.url", ...)``);
      2. the process environment (``DATABASE_URL``);
      3. ``backend/.env`` through the application's existing Settings loader
         (``app.core.config``), which is the same source the app uses.

    A ``sqlalchemy.url`` embedded in the ini file is rejected. Conflicting
    explicit Config and environment URLs are rejected rather than silently
    choosing one. The resolved URL is never logged; only its source is.
    """
    _assert_no_ini_url()

    config_url = (config.get_main_option("sqlalchemy.url") or "").strip()
    env_url = (os.environ.get("DATABASE_URL") or "").strip()

    if config_url and env_url and config_url != env_url:
        raise RuntimeError(
            "Conflicting Alembic sqlalchemy.url and DATABASE_URL; refusing "
            "to choose a database target. Supply only one explicit URL."
        )

    if config_url:
        logger.info("Alembic database URL source: config")
        return config_url

    if env_url:
        logger.info("Alembic database URL source: env")
        return env_url

    try:
        from app.core.config import settings
    except (ImportError, ValidationError):
        # Settings are absent or cannot be validated; fall through to the
        # explicit missing-URL error. Programming errors are not caught.
        settings_url = ""
    else:
        settings_url = (settings.DATABASE_URL or "").strip()

    if settings_url:
        logger.info("Alembic database URL source: settings")
        return settings_url

    raise RuntimeError(
        "No database URL configured. Supply an explicit Alembic "
        "sqlalchemy.url or set DATABASE_URL."
    )


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = _database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = create_engine(
        _database_url(),
        poolclass=pool.NullPool,
    )
    try:
        with connectable.connect() as connection:
            context.configure(
                connection=connection, target_metadata=target_metadata
            )

            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
