from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.admission.admission_note_repository import (
    SqlAlchemyAdmissionNoteRepository,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.infrastructure.persistence.admission.admission_notes_table import (
        admission_notes_table,
    )
    from app.infrastructure.persistence.admission.admission_requests_table import (
        admission_requests_table,
    )

    admission_requests_table.create(engine)
    admission_notes_table.create(engine)
    yield engine
    admission_notes_table.drop(engine)
    admission_requests_table.drop(engine)


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def request_repo(session):
    return SqlAlchemyAdmissionRequestRepository(session, tenant_id="school-1")


@pytest.fixture
def note_repo(session):
    return SqlAlchemyAdmissionNoteRepository(session, tenant_id="school-1")