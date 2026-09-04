"""ACT-04 - Admission Arabic name fields - application tests.

Verifies CreateAdmissionRequest carries the Arabic identity end-to-end
through the DTO, that a Latin-only create leaves Arabic None (never
inferred), and that an over-long Arabic name maps to VALIDATION.
"""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.admission.commands import CreateAdmissionRequestCommand
from app.application.admission.handlers import (
    CreateAdmissionRequestHandler,
    _AdmissionReferenceValidator,
)
from app.db.base import Base
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository

AR_FIRST = "محمد"
AR_LAST = "بن احمد"
TENANT = "tenant-a"


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    from app.infrastructure.persistence.admission.admission_requests_table import (
        admission_requests_table,
    )

    admission_requests_table.create(engine)
    s = Session(engine)
    s.add_all(
        [
            Program(
                id="prog-1", school_id=TENANT, tenant_id=TENANT, version=1,
                code="P1", name="Prog",
            ),
            Curriculum(
                id="cur-1", school_id=TENANT, tenant_id=TENANT, version=1,
                program_id="prog-1", code="CUR", name="Default",
            ),
            Level(
                id="lvl-1", school_id=TENANT, tenant_id=TENANT, version=1,
                curriculum_id="cur-1", code="L1", name="Level One",
            ),
        ]
    )
    s.commit()
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


def _handle(session, **kw):
    handler = CreateAdmissionRequestHandler(
        SqlAlchemyAdmissionRequestRepository(session, tenant_id=TENANT),
        SessionUnitOfWork(session),
        InMemoryEventPublisher(),
        _AdmissionReferenceValidator(
            ProgramRepository(session), LevelRepository(session),
            CurriculumRepository(session), StudentRepository(session),
            SubjectRepository(session),
        ),
    )
    return handler.handle(
        CreateAdmissionRequestCommand(
            tenant_id=TENANT, first_name="Ada", last_name="Lovelace",
            program_id="prog-1", level_id="lvl-1", **kw,
        )
    )


class TestCreateArabic:
    def test_create_with_arabic(self, session) -> None:
        result = _handle(session, first_name_ar=AR_FIRST, last_name_ar=AR_LAST)
        assert result.is_success
        dto = result.unwrap()
        assert dto.first_name_ar == AR_FIRST
        assert dto.last_name_ar == AR_LAST
        assert dto.first_name == "Ada"  # Latin unchanged

    def test_create_latin_only_leaves_arabic_none(self, session) -> None:
        result = _handle(session)
        assert result.is_success
        dto = result.unwrap()
        assert dto.first_name_ar is None
        assert dto.last_name_ar is None

    def test_overlong_arabic_is_validation(self, session) -> None:
        result = _handle(session, first_name_ar="x" * 101)
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"
