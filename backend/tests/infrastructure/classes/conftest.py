from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.classes.class_repository import (
    SqlAlchemyClassRepository,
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
    from app.infrastructure.persistence.classes.class_tables import (
        classes_table,
    )
    from app.infrastructure.persistence.program.program_table import (
        program_table,
    )

    # ADR-039 §8 core shapes — ``classes`` 1:1 with the live legacy
    # table + the additive tenant_id/version columns (migration
    # a98ef970128f). The certified parent-anchor tables (programs /
    # academic_years — modernized shapes with tenant_id) are created
    # for the parity probes (R-02/R-03 — read-only counts).
    classes_table.create(engine)
    program_table.create(engine)
    academic_years_table.create(engine)
    yield engine
    academic_years_table.drop(engine)
    program_table.drop(engine)
    classes_table.drop(engine)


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
        "classes": SqlAlchemyClassRepository(
            session, tenant_id="school-1"
        ),
    }


@pytest.fixture
def seed(session, repos):
    """Classes seeded through the repository (UoW-commit parity: the
    test owns commit). Parent anchors (program/year) are seeded first
    for the parity probes."""

    # Anchor-insert dedup (per-test — each program/year row is seeded
    # at most once; core tables carry the unique (school_id, code)).
    _seeded_programs: set[str] = set()
    _seeded_years: set[str] = set()

    def _seed(
        *,
        tenant_id: str = "school-1",
        code: str = "CLS-01",
        name: str = "Grade 10 Alpha",
        program_id: str = "prog-1",
        academic_year_id: str = "year-1",
        display_order: int = 1,
    ):
        from datetime import date, datetime
        from sqlalchemy import insert

        from app.domains.classes.entities.classes import Class
        from app.infrastructure.persistence.academic_year.academic_year_tables import (
            academic_years_table,
        )
        from app.infrastructure.persistence.program.program_table import (
            program_table,
        )

        now = datetime(2026, 1, 1)
        if program_id not in _seeded_programs:
            _seeded_programs.add(program_id)
            session.execute(
                insert(program_table).values(
                    id=program_id, school_id=tenant_id, tenant_id=tenant_id,
                    code="P1", name="Program One", description=None,
                    display_order=1, is_active=True,
                    created_at=now, updated_at=now,
                    created_by=None, updated_by=None, version=1,
                )
            )
        if academic_year_id not in _seeded_years:
            _seeded_years.add(academic_year_id)
            session.execute(
                insert(academic_years_table).values(
                    id=academic_year_id, school_id=tenant_id,
                    tenant_id=tenant_id, name="2025-2026",
                    start_date=date(2025, 9, 1), end_date=date(2026, 6, 30),
                    status="PLANNED", is_current=False,
                    created_at=now, updated_at=now,
                    version=1,
                )
            )

        repo = SqlAlchemyClassRepository(session, tenant_id=tenant_id)
        entity = Class.create(
            tenant_id=tenant_id,
            program_id=program_id,
            academic_year_id=academic_year_id,
            code=code,
            name=name,
            capacity=30,
            display_order=display_order,
        )
        repo.add(entity)
        session.commit()
        entity.pull_events()
        return repo.get_by_id(entity.id)

    return _seed