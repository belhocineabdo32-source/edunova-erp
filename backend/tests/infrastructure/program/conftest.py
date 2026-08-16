from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.infrastructure.persistence.program.level_repository import (
    SqlAlchemyLevelRepository,
)
from app.infrastructure.persistence.program.program_repository import (
    SqlAlchemyProgramRepository,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    # Reference tables consumed by the delete guard (ADR-031 R-3). Only the
    # minimal column sets needed for the guard's COUNT(*) queries.
    # ``enrollments``/``groups`` reference programs and levels; ``levels``
    # references programs via ``program_id`` (production columns).
    with engine.begin() as conn:
        for table in ("enrollments", "groups"):
            conn.execute(
                text(
                    f"CREATE TABLE {table} "
                    "(id VARCHAR(36) PRIMARY KEY, "
                    "program_id VARCHAR(36), level_id VARCHAR(36))"
                )
            )
    from app.infrastructure.persistence.program.curriculum_table import (
        curriculum_table,
    )
    from app.infrastructure.persistence.program.level_table import level_table
    from app.infrastructure.persistence.program.program_table import (
        program_table,
    )

    program_table.create(engine)
    curriculum_table.create(engine)
    level_table.create(engine)
    yield engine
    program_table.drop(engine)
    level_table.drop(engine)
    curriculum_table.drop(engine)


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def program_repo(session):
    return SqlAlchemyProgramRepository(session, tenant_id="school-1")


@pytest.fixture
def level_repo(session):
    return SqlAlchemyLevelRepository(session, tenant_id="school-1")