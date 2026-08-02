from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)
from app.infrastructure.persistence.group.group_table import metadata
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:", echo=False)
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
    return SqlAlchemyGroupRepository(session)


@pytest.fixture
def uow(session):
    return SessionUnitOfWork(session)
