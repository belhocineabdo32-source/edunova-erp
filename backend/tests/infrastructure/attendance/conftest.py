from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.attendance.attendance_record_repository import (
    SqlAlchemyAttendanceRecordRepository,
)
from app.infrastructure.persistence.attendance.learning_session_repository import (
    SqlAlchemyLearningSessionRepository,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.infrastructure.persistence.attendance.attendance_record_table import (
        attendance_record_table,
    )
    from app.infrastructure.persistence.attendance.learning_session_table import (
        learning_session_table,
    )

    attendance_record_table.create(engine)
    learning_session_table.create(engine)
    yield engine
    attendance_record_table.drop(engine)
    learning_session_table.drop(engine)


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def attendance_repo(session):
    return SqlAlchemyAttendanceRecordRepository(session, tenant_id="school-1")


@pytest.fixture
def session_repo(session):
    return SqlAlchemyLearningSessionRepository(session, tenant_id="school-1")
