"""Test fixtures for outbox/inbox infrastructure — I-001 tests.

Creates in-memory SQLite tables for the outbox and inbox tables.
Follows the existing test patterns (finance/conftest.py precedent).
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.outbox.outbox_tables import (
    inbox_processed_facts_table,
    outbox_entries_table,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    # Create tables using the outbox metadata directly
    outbox_entries_table.create(engine)
    inbox_processed_facts_table.create(engine)
    yield engine
    inbox_processed_facts_table.drop(engine)
    outbox_entries_table.drop(engine)


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def outbox_repo(session):
    from app.infrastructure.persistence.outbox.outbox_repository import (
        SqlAlchemyOutboxEntryRepository,
    )

    return SqlAlchemyOutboxEntryRepository(session, tenant_id="school-1")


@pytest.fixture
def inbox_repo(session):
    from app.infrastructure.persistence.outbox.inbox_repository import (
        SqlAlchemyInboxProcessedFactRepository,
    )

    return SqlAlchemyInboxProcessedFactRepository(session, tenant_id="school-1")
