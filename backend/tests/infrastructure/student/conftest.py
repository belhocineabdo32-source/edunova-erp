from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.student.student_repository import (
    SqlAlchemyStudentRepository,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.infrastructure.persistence.admission.admission_requests_table import (
        admission_requests_table,
    )
    from app.infrastructure.persistence.assessment.assessment_tables import (
        assessment_results_table,
    )
    from app.infrastructure.persistence.student.guardian_tables import (
        guardians_table,
        student_guardians_table,
    )
    from app.infrastructure.persistence.student.student_tables import (
        students_table,
    )
    from app.models.enrollment import Enrollment

    # ADR-037 §8 core shape — 1:1 with the live legacy table + the
    # additive tenant_id/version columns + the inlined unique
    # (migration e4f8a1b2c9d6). The certified-consumer tables
    # (enrollments / admission_requests / assessment_results) are
    # created for the deactivate-guard probe (ADR-037 R-3 — read-only
    # counts).
    students_table.create(engine)
    Enrollment.__table__.create(engine)
    admission_requests_table.create(engine)
    assessment_results_table.create(engine)
    # ACT-26 (ADR-037 §18.5) — the two guardian tables, with
    # ``uq_student_guardian_pair`` inlined for sqlite (BCMP-006/007
    # precedent). Created after ``students``; dropped before it.
    guardians_table.create(engine)
    student_guardians_table.create(engine)
    yield engine
    student_guardians_table.drop(engine)
    guardians_table.drop(engine)
    assessment_results_table.drop(engine)
    admission_requests_table.drop(engine)
    Enrollment.__table__.drop(engine)
    students_table.drop(engine)


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def repos(session):
    return {
        "students": SqlAlchemyStudentRepository(
            session, tenant_id="school-1"
        ),
    }


@pytest.fixture
def seed(session, repos):
    """Students seeded through the repository (UoW-commit parity: the
    test owns commit)."""

    def _seed(*, tenant_id: str = "school-1", student_code: str = "STU-0001"):
        from app.domains.student.entities.student import Gender, Student

        repo = SqlAlchemyStudentRepository(session, tenant_id=tenant_id)
        student = Student.create(
            tenant_id=tenant_id,
            student_code=student_code,
            first_name="Ada",
            last_name="Lovelace",
            gender=Gender.FEMALE,
            email="ada@example.com",
            guardian_name="Mary",
        )
        repo.add(student)
        session.commit()
        student.pull_events()
        return repo.get_by_id(student.id)

    return _seed