import pytest

from sqlalchemy.orm import Session

from tests.database import (
    TestingSessionLocal,
    create_database,
    drop_database,
)


@pytest.fixture(scope="session", autouse=True)
def setup_database():

    create_database()

    yield

    drop_database()


@pytest.fixture()
def db() -> Session:

    drop_database()
    create_database()

    session = TestingSessionLocal()

    try:
        yield session

    finally:
        session.rollback()
        session.close()
