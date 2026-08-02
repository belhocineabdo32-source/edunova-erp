from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)
from app.infrastructure.persistence.group.group_table import metadata


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    # Reference tables consumed by the delete guard (ADR-030 R-3). Only the
    # minimal column set needed for the guard's COUNT(*) queries.
    # ``enrollments`` references groups via ``current_group_id`` (production
    # column; ADR-030 R-3 reference inventory) — mirrors live schema.
    with engine.begin() as conn:
        for table in (
            "enrollment_group_assignments",
            "lessons",
            "learning_sessions",
        ):
            conn.execute(
                text(
                    f"CREATE TABLE {table} "
                    "(id VARCHAR(36) PRIMARY KEY, group_id VARCHAR(36))"
                )
            )
        conn.execute(
            text(
                "CREATE TABLE enrollments "
                "(id VARCHAR(36) PRIMARY KEY, current_group_id VARCHAR(36))"
            )
        )
    metadata.create_all(engine)
    yield engine
    metadata.drop_all(engine)


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def repo(session):
    return SqlAlchemyGroupRepository(session, tenant_id="school-1")
