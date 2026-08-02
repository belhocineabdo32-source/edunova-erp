import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.enrollment.enrollment_repository import (
    SqlAlchemyEnrollmentRepository,
)
from app.infrastructure.persistence.enrollment.enrollment_table import metadata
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
    # Tenant-scoped per ADR-028 §9 / BCMP-001 pattern (unscoped writes refuse).
    return SqlAlchemyEnrollmentRepository(session, tenant_id="tenant-1")


@pytest.fixture
def uow(session):
    return SessionUnitOfWork(session)
