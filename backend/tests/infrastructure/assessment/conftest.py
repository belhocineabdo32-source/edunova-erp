from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.assessment.assessment_repository import (
    SqlAlchemyAssessmentRepository,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.infrastructure.persistence.assessment.assessment_tables import (
        assessment_notes_table,
        assessment_results_table,
        assessments_table,
    )

    assessments_table.create(engine)
    assessment_results_table.create(engine)
    assessment_notes_table.create(engine)
    yield engine
    assessment_notes_table.drop(engine)
    assessment_results_table.drop(engine)
    assessments_table.drop(engine)


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def repo(session):
    return SqlAlchemyAssessmentRepository(session, tenant_id="school-1")