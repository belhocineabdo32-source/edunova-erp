"""ACT-04 (Product Truth P-07) - Admission Arabic name fields - domain tests.

Verifies the two independent, NULLABLE Arabic identity attributes on the
Applicant VO: stored independently of the Latin names, accept Unicode,
default to None, are bounded at 100 chars, and are carried on the
AdmissionRequestCreated event. Never derived from the Latin names.
"""
from __future__ import annotations

import pytest

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.exceptions import InvalidAdmissionConfigurationError
from app.domains.admission.value_objects.applicant import Applicant

AR_FIRST = "محمد"
AR_LAST = "بن احمد"


def _applicant(**kw) -> Applicant:
    return Applicant(
        first_name=kw.pop("first_name", "Ada"),
        last_name=kw.pop("last_name", "Lovelace"),
        **kw,
    )


def _create(**kw) -> AdmissionRequest:
    return AdmissionRequest.create(
        tenant_id="school-a",
        applicant=kw.pop("applicant", _applicant()),
        program_id="prog-1",
        level_id="lvl-1",
        **kw,
    )


class TestApplicantArabicFields:
    def test_create_with_arabic_names(self) -> None:
        a = _applicant(first_name_ar=AR_FIRST, last_name_ar=AR_LAST)
        assert a.first_name_ar == AR_FIRST
        assert a.last_name_ar == AR_LAST

    def test_missing_arabic_defaults_none(self) -> None:
        a = _applicant()
        assert a.first_name_ar is None
        assert a.last_name_ar is None

    def test_arabic_accepts_unicode_diacritics(self) -> None:
        a = _applicant(
            first_name_ar="محمّد",
            last_name_ar="عَلِيّ",
        )
        assert a.first_name_ar == "محمّد"
        assert a.last_name_ar == "عَلِيّ"

    def test_latin_and_arabic_coexist_independently(self) -> None:
        a = _applicant(first_name_ar=AR_FIRST, last_name_ar=AR_LAST)
        assert a.first_name == "Ada"
        assert a.last_name == "Lovelace"
        assert a.first_name_ar == AR_FIRST
        assert a.last_name_ar == AR_LAST

    def test_arabic_length_bounded_at_100(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(first_name_ar="x" * 101)
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(last_name_ar="x" * 101)


class TestCreatedEventCarriesArabic:
    def test_event_carries_arabic(self) -> None:
        request = _create(
            applicant=_applicant(first_name_ar=AR_FIRST, last_name_ar=AR_LAST)
        )
        created = request.pull_events()[0]
        assert created.first_name_ar == AR_FIRST
        assert created.last_name_ar == AR_LAST

    def test_event_none_when_absent(self) -> None:
        created = _create().pull_events()[0]
        assert created.first_name_ar is None
        assert created.last_name_ar is None
