from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.subject.subject_repository import (
    SqlAlchemySubjectRepository,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.infrastructure.persistence.subject.subject_tables import (
        subjects_table,
    )
    from app.models.enrollment import Enrollment
    from app.models.group import Group

    # ADR-036 §8 core shape — 1:1 with the live legacy table + the
    # additive tenant_id/version columns (migration d7a1b2c3e4f5). The
    # certified-consumer tables (enrollments/groups) are created for the
    # deactivate-guard probe (ADR-036 R-3/R-4 — read-only counts).
    subjects_table.create(engine)
    Enrollment.__table__.create(engine)
    Group.__table__.create(engine)
    yield engine
    Group.__table__.drop(engine)
    Enrollment.__table__.drop(engine)
    subjects_table.drop(engine)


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
        "subjects": SqlAlchemySubjectRepository(
            session, tenant_id="school-1"
        ),
    }


@pytest.fixture
def seed(session, repos):
    """Subjects seeded through the repository (UoW-commit parity: the
    test owns commit)."""

    def _seed(*, tenant_id: str = "school-1", code: str = "MATH",
              name: str = "Mathematics"):
        from app.domains.subject.entities.subject import Subject

        repo = SqlAlchemySubjectRepository(session, tenant_id=tenant_id)
        subject = Subject.create(
            tenant_id=tenant_id, code=code, name=name,
            description="Algebra & geometry", display_order=1,
        )
        repo.add(subject)
        session.commit()
        subject.pull_events()
        return repo.get_by_id(subject.id)

    return _seed