import pytest


@pytest.fixture(scope="session", autouse=True)
def setup_database() -> None:
    yield


@pytest.fixture()
def db() -> None:
    return None
