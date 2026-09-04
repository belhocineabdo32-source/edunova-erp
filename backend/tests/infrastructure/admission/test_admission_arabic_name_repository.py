"""ACT-04 - Admission Arabic name fields - repository round-trip test.

Verifies the greenfield ``admission_requests`` table (with the new
nullable Arabic columns) round-trips Unicode Arabic applicant names
through the zero-translation mapper, and that a Latin-only request keeps
NULL Arabic (no auto-generation).
"""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.value_objects.applicant import Applicant
from app.infrastructure.persistence.admission.admission_requests_table import (
    admission_requests_table,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)

AR_FIRST = "محمد"
AR_LAST = "بن احمد"
TENANT = "school-1"


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    admission_requests_table.create(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


def _add(session, **applicant_kw) -> AdmissionRequest:
    request = AdmissionRequest.create(
        tenant_id=TENANT,
        applicant=Applicant(first_name="Ada", last_name="Lovelace", **applicant_kw),
        program_id="prog-1",
        level_id="lvl-1",
    )
    request.pull_events()
    repo = SqlAlchemyAdmissionRequestRepository(session, tenant_id=TENANT)
    repo.add(request)
    session.commit()
    return request


class TestAdmissionArabicRepository:
    def test_roundtrip_arabic_names(self, session) -> None:
        request = _add(session, first_name_ar=AR_FIRST, last_name_ar=AR_LAST)
        reloaded = SqlAlchemyAdmissionRequestRepository(
            session, tenant_id=TENANT
        ).get_by_id(request.id)
        assert reloaded.applicant.first_name_ar == AR_FIRST
        assert reloaded.applicant.last_name_ar == AR_LAST
        # Latin unchanged.
        assert reloaded.applicant.first_name == "Ada"

    def test_latin_only_keeps_arabic_null(self, session) -> None:
        request = _add(session)
        reloaded = SqlAlchemyAdmissionRequestRepository(
            session, tenant_id=TENANT
        ).get_by_id(request.id)
        assert reloaded.applicant.first_name_ar is None
        assert reloaded.applicant.last_name_ar is None
