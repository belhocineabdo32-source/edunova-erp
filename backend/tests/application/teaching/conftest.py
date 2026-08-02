import pytest


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    yield
