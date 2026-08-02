from __future__ import annotations

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.infrastructure.persistence.identity.role_assignment_repository import (
    SqlAlchemyRoleAssignmentRepository,
)
from app.infrastructure.persistence.identity.role_repository import (
    SqlAlchemyRoleRepository,
)
from app.infrastructure.persistence.identity.session_repository import (
    SqlAlchemySessionRepository,
)
from app.infrastructure.persistence.identity.tables import metadata
from app.infrastructure.persistence.identity.user_repository import (
    SqlAlchemyUserRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Override the root PostgreSQL fixture for isolated persistence tests."""
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:", echo=False)

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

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
def user_repo(session):
    return SqlAlchemyUserRepository(session)


@pytest.fixture
def role_repo(session):
    return SqlAlchemyRoleRepository(session)


@pytest.fixture
def role_assignment_repo(session):
    return SqlAlchemyRoleAssignmentRepository(session)


@pytest.fixture
def identity_session_repo(session):
    return SqlAlchemySessionRepository(session)


@pytest.fixture
def uow(session):
    return SessionUnitOfWork(session)
