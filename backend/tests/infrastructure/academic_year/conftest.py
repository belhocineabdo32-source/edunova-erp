from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.academic_year.academic_year_repository import (
    SqlAlchemyAcademicYearRepository,
)


@pytest.fixture(scope="session")
def setup_database():
    yield


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.infrastructure.persistence.academic_year.academic_year_tables import (
        academic_years_table,
    )
    from app.models.class_model import Class

    # ADR-038 §8 core shape — 1:1 with the live legacy table + the
    # additive tenant_id/version columns + the inlined unique
    # (migration f6b1a2c3d4e5). The legacy-consumer table (classes) is
    # created for the close-guard probe (ADR-038 R-3 — read-only
    # counts; the legacy classes table has no tenant_id — the probe
    # scopes by school_id, ADR-027).
    academic_years_table.create(engine)
    Class.__table__.create(engine)
    yield engine
    Class.__table__.drop(engine)
    academic_years_table.drop(engine)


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
        "academic_years": SqlAlchemyAcademicYearRepository(
            session, tenant_id="school-1"
        ),
    }
