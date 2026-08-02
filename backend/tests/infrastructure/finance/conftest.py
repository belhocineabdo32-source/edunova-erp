import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.finance.billing_account_repository import (
    SqlAlchemyBillingAccountRepository,
)
from app.infrastructure.persistence.finance.cash_session_repository import (
    SqlAlchemyCashSessionRepository,
)
from app.infrastructure.persistence.finance.tables import metadata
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
def billing_repo(session):
    return SqlAlchemyBillingAccountRepository(session)


@pytest.fixture
def cash_repo(session):
    return SqlAlchemyCashSessionRepository(session)


@pytest.fixture
def uow(session):
    return SessionUnitOfWork(session)
