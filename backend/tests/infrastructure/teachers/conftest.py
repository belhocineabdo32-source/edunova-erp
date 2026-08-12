from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.teachers.teacher_repository import (
    SqlAlchemyTeacherRepository,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.infrastructure.persistence.teachers.teacher_tables import (
        teachers_table,
    )

    # ADR-041 §8 core shape — ``teachers`` 1:1 with the live legacy
    # table (9 columns) + the additive tenant_id/version/is_active +
    # profile carrier columns (migration c2a3b4c5d6e7). FKs live in PG
    # (user_id -> users.id; unique indexes pre-exist) — the core table
    # mirrors the shape only.
    teachers_table.create(engine)
    yield engine
    teachers_table.drop(engine)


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
        "teachers": SqlAlchemyTeacherRepository(
            session, tenant_id="school-1"
        ),
    }


@pytest.fixture
def seed(session, repos):
    """Teachers seeded through the repository (UoW-commit parity: the
    test owns commit)."""

    def _seed(
        *,
        tenant_id: str = "school-1",
        employee_code: str = "T-001",
        email: str = "t001@example.com",
    ):
        from datetime import date

        from app.domains.teachers.entities.teacher import Teacher

        repo = SqlAlchemyTeacherRepository(session, tenant_id=tenant_id)
        entity = Teacher.create(
            tenant_id=tenant_id,
            user_id=f"user-{employee_code}",
            employee_code=employee_code,
            first_name="First",
            last_name="Teacher",
            email=email,
            phone="0551234567",
            specialization="Mathematics",
            qualification="Master",
            hire_date=date(2024, 9, 1),
            salary=__import__("decimal").Decimal("80000.00"),
        )
        repo.add(entity)
        session.commit()
        entity.pull_events()
        return repo.get_by_id(entity.id)

    return _seed
