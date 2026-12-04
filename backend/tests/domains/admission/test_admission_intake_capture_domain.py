"""ACT-01 — Admission as the single student intake — domain tests.

The API suite proves what gets committed; this one proves the aggregate
refuses on its own, with no router, no session and no port in the way. Three
owner decisions are pinned here:

* **DECISION 1 — gender is captured, never invented.** ``students.gender`` is
  NOT NULL with exactly MALE/FEMALE, the mandate forbids making it nullable,
  forbids a default and forbids inference, and it names the frontend's
  ``empty -> MALE`` fabrication as INVALID. So the aggregate carries the value
  as an **optional** field whose absence is a real state that blocks
  *materialization* — and no module in ``app/`` names either enum member, so
  there is nowhere for a default to hide (``test_no_module_names_a_gender``).

* **DECISION 2 — the relationship describes a pair.** ADR-037 §18.5 makes
  ``student_guardians.relationship`` an attribute of (student, guardian), so a
  relationship without ``guardian_id`` is a configuration error rather than a
  value to store, while a guardian without a relationship is the ordinary gap
  DECISION 3 has an operator fill.

* **DECISION 3 — no backfill, ever.** ``supply_intake_data`` is the operator's
  path and is deliberately not shaped like a bulk fix: one request, by id,
  values the operator supplied. It refuses a value that contradicts one
  already captured instead of substituting it, and treats an identical value
  as a no-op — which is what makes a retried materialization write nothing.

And one invariant that belongs to neither decision: ``record_materialized_student``
is idempotent **by refusal, not by overwrite**, so "exactly one Student after
successful materialization" survives a caller that forgets to check first.

E-1 is asserted structurally too: nothing under ``app/domains/admission/``
imports the Student BC, which is why both value objects re-declare the PG
labels rather than importing ``Gender`` and ``GuardianRelationship``.
"""
from __future__ import annotations

from dataclasses import fields
from pathlib import Path

import pytest

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.exceptions import (
    InvalidAdmissionConfigurationError,
    InvalidAdmissionStateError,
)
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.applicant_gender import ApplicantGender
from app.domains.admission.value_objects.guardian_data import GuardianData
from app.domains.admission.value_objects.guardian_relationship import (
    AdmissionGuardianRelationship,
)

GUARDIAN_ID = "grd-1"
STUDENT_ID = "stu-1"
OTHER_STUDENT_ID = "stu-2"

ADMISSION_DOMAIN = Path("app/domains/admission")
APP_ROOT = Path("app")


def _applicant(**kw) -> Applicant:
    return Applicant(
        first_name=kw.pop("first_name", "Yacine"),
        last_name=kw.pop("last_name", "Haddad"),
        **kw,
    )


def _create(**kw) -> AdmissionRequest:
    return AdmissionRequest.create(
        tenant_id=kw.pop("tenant_id", "school-a"),
        applicant=kw.pop("applicant", _applicant()),
        program_id=kw.pop("program_id", "prg-1"),
        level_id=kw.pop("level_id", "lvl-1"),
        **kw,
    )


def _confirmed(**kw) -> AdmissionRequest:
    """A CONFIRMED request, reached through the real §19.4 edge NEW -> CONFIRMED."""
    request = _create(**kw)
    request.confirm(changed_by="usr-1")
    request.pull_events()
    request.pull_status_history()
    return request


def _python_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.py") if "__pycache__" not in p.parts)


class TestApplicantGenderVo:
    """DECISION 1's token set, and nothing beside it."""

    def test_exactly_the_two_pg_labels(self) -> None:
        assert [m.value for m in ApplicantGender] == ["MALE", "FEMALE"]

    def test_name_equals_value(self) -> None:
        """The mapper writes ``.name`` on one side and ``.value`` on the other;
        they agree, so neither spelling can drift into the DB."""
        for member in ApplicantGender:
            assert member.name == member.value

    def test_it_serialises_as_its_label(self) -> None:
        assert str(ApplicantGender.FEMALE.value) == "FEMALE"
        assert ApplicantGender("MALE") is ApplicantGender.MALE

    @pytest.mark.parametrize(
        "token",
        ["UNKNOWN", "OTHER", "UNSPECIFIED", "PREFER_NOT_TO_SAY", "N_A", "MIXED"],
    )
    def test_no_escape_hatch_member(self, token: str) -> None:
        """An "unknown" member would be a default by another name: every
        applicant would get one and the NOT NULL column would accept it."""
        assert token not in ApplicantGender.__members__

    @pytest.mark.parametrize("token", ["male", "female", "M", "F", ""])
    def test_it_rejects_a_non_label(self, token: str) -> None:
        with pytest.raises(ValueError):
            ApplicantGender(token)


class TestGuardianRelationshipVo:
    """DECISION 2's token set — *"father / mother / other"*, and the PG
    ``guardianrelationship`` type is not extended by this act."""

    def test_exactly_the_three_pg_labels(self) -> None:
        assert [m.value for m in AdmissionGuardianRelationship] == [
            "FATHER",
            "MOTHER",
            "OTHER",
        ]

    def test_the_labels_are_the_product_truth_three(self) -> None:
        lowered = [m.value.lower() for m in AdmissionGuardianRelationship]
        assert lowered == ["father", "mother", "other"]

    def test_name_equals_value(self) -> None:
        for member in AdmissionGuardianRelationship:
            assert member.name == member.value

    @pytest.mark.parametrize(
        "token", ["TUTOR", "GUARDIAN", "GRANDPARENT", "SIBLING", "UNCLE", "SELF"]
    )
    def test_the_act_adds_no_new_relationship(self, token: str) -> None:
        assert token not in AdmissionGuardianRelationship.__members__


class TestApplicantCarriesTheGender:
    def test_it_defaults_to_none(self) -> None:
        """Absence is a legal state, not a degraded one: pre-ACT-01 requests
        have no gender and DECISION 3 forbids backfilling them."""
        assert _applicant().gender is None

    def test_it_holds_a_captured_value(self) -> None:
        assert _applicant(gender=ApplicantGender.FEMALE).gender is (
            ApplicantGender.FEMALE
        )

    def test_capturing_it_changes_nothing_else(self) -> None:
        """Every other field of the VO is untouched — checked over
        ``fields()`` so a field added later is covered without an edit."""
        plain = _applicant()
        gendered = _applicant(gender=ApplicantGender.MALE)
        differing = [
            f.name
            for f in fields(Applicant)
            if getattr(plain, f.name) != getattr(gendered, f.name)
        ]
        assert differing == ["gender"]

    def test_the_vo_is_frozen(self) -> None:
        """No in-place gender assignment anywhere: ``supply_intake_data`` has to
        go through ``replace``, which is why a contradiction is checkable."""
        with pytest.raises(Exception):
            _applicant().gender = ApplicantGender.MALE  # type: ignore[misc]


class TestCreateCapturesIntake:
    def test_both_fields_default_to_none(self) -> None:
        request = _create()
        assert request.applicant.gender is None
        assert request.guardian_relationship is None

    def test_it_captures_both(self) -> None:
        request = _create(
            applicant=_applicant(gender=ApplicantGender.FEMALE),
            guardian_id=GUARDIAN_ID,
            guardian_relationship=AdmissionGuardianRelationship.MOTHER,
        )
        assert request.applicant.gender is ApplicantGender.FEMALE
        assert request.guardian_relationship is (
            AdmissionGuardianRelationship.MOTHER
        )
        assert request.guardian_id == GUARDIAN_ID

    def test_a_relationship_without_a_guardian_is_refused(self) -> None:
        """§18.5 — the value is an attribute of the (student, guardian) pair,
        and there is no pair to describe."""
        with pytest.raises(InvalidAdmissionConfigurationError) as excinfo:
            _create(guardian_relationship=AdmissionGuardianRelationship.FATHER)
        assert "guardian" in str(excinfo.value).lower()

    def test_the_free_text_pair_does_not_satisfy_it(self) -> None:
        """§18.6 — the two representations never synchronise, so the seed pair
        is not a guardian for this purpose."""
        with pytest.raises(InvalidAdmissionConfigurationError):
            _create(
                guardian=GuardianData(guardian_name="Mary", guardian_phone="055"),
                guardian_relationship=AdmissionGuardianRelationship.MOTHER,
            )

    def test_a_guardian_without_a_relationship_is_legal(self) -> None:
        """The converse gap is the one DECISION 3 has an operator fill."""
        request = _create(guardian_id=GUARDIAN_ID)
        assert request.guardian_id == GUARDIAN_ID
        assert request.guardian_relationship is None

    def test_a_gender_without_a_guardian_is_legal(self) -> None:
        request = _create(applicant=_applicant(gender=ApplicantGender.MALE))
        assert request.applicant.gender is ApplicantGender.MALE
        assert request.guardian_id is None

    def test_the_created_event_carries_neither_token(self) -> None:
        """ADR-033 §11's vocabulary freeze: ACT-01 stores columns, it does not
        amend a ratified payload."""
        request = _create(
            applicant=_applicant(gender=ApplicantGender.FEMALE),
            guardian_id=GUARDIAN_ID,
            guardian_relationship=AdmissionGuardianRelationship.MOTHER,
        )
        (created,) = request.pull_events()
        payload = vars(created)
        assert "gender" not in payload
        assert "guardian_relationship" not in payload


class TestSupplyIntakeData:
    """DECISION 3's operator path: one record, by id, values a human supplied."""

    def test_no_arguments_is_a_no_op(self) -> None:
        request = _confirmed()
        before = request.version
        request.supply_intake_data()
        assert request.version == before
        assert request.applicant.gender is None

    def test_it_supplies_a_missing_gender(self) -> None:
        request = _confirmed()
        before = request.version
        request.supply_intake_data(gender=ApplicantGender.FEMALE)
        assert request.applicant.gender is ApplicantGender.FEMALE
        assert request.version == before + 1

    def test_it_supplies_a_missing_relationship(self) -> None:
        request = _confirmed(guardian_id=GUARDIAN_ID)
        request.supply_intake_data(
            guardian_relationship=AdmissionGuardianRelationship.OTHER
        )
        assert request.guardian_relationship is (
            AdmissionGuardianRelationship.OTHER
        )

    def test_both_at_once_bump_the_version_exactly_once(self) -> None:
        request = _confirmed(guardian_id=GUARDIAN_ID)
        before = request.version
        request.supply_intake_data(
            gender=ApplicantGender.MALE,
            guardian_relationship=AdmissionGuardianRelationship.FATHER,
        )
        assert request.version == before + 1

    def test_an_identical_value_is_a_no_op(self) -> None:
        """What makes a retried materialization write nothing."""
        request = _confirmed(
            applicant=_applicant(gender=ApplicantGender.MALE),
            guardian_id=GUARDIAN_ID,
            guardian_relationship=AdmissionGuardianRelationship.FATHER,
        )
        before = request.version
        request.supply_intake_data(
            gender=ApplicantGender.MALE,
            guardian_relationship=AdmissionGuardianRelationship.FATHER,
        )
        assert request.version == before

    def test_a_contradicting_gender_is_refused_not_substituted(self) -> None:
        request = _confirmed(applicant=_applicant(gender=ApplicantGender.MALE))
        with pytest.raises(InvalidAdmissionStateError) as excinfo:
            request.supply_intake_data(gender=ApplicantGender.FEMALE)
        assert "MALE" in str(excinfo.value)
        assert request.applicant.gender is ApplicantGender.MALE

    def test_a_contradicting_relationship_is_refused(self) -> None:
        request = _confirmed(
            guardian_id=GUARDIAN_ID,
            guardian_relationship=AdmissionGuardianRelationship.MOTHER,
        )
        with pytest.raises(InvalidAdmissionStateError) as excinfo:
            request.supply_intake_data(
                guardian_relationship=AdmissionGuardianRelationship.FATHER
            )
        assert "MOTHER" in str(excinfo.value)
        assert request.guardian_relationship is (
            AdmissionGuardianRelationship.MOTHER
        )

    def test_a_relationship_still_needs_a_guardian(self) -> None:
        request = _confirmed()
        with pytest.raises(InvalidAdmissionConfigurationError) as excinfo:
            request.supply_intake_data(
                guardian_relationship=AdmissionGuardianRelationship.OTHER
            )
        assert "guardian" in str(excinfo.value).lower()
        assert request.guardian_relationship is None

    def test_it_is_not_a_transition(self) -> None:
        """§19.4's matrix is exhaustive and ACT-01 adds no edge: supplying data
        appends no history row, publishes no event and moves no status."""
        request = _confirmed(guardian_id=GUARDIAN_ID)
        request.supply_intake_data(
            gender=ApplicantGender.MALE,
            guardian_relationship=AdmissionGuardianRelationship.FATHER,
        )
        assert request.status is AdmissionStatus.CONFIRMED
        assert request.pull_status_history() == []
        assert request.pull_events() == []

    def test_a_refusal_leaves_the_version_alone(self) -> None:
        """A rejected supply is not a partial write."""
        request = _confirmed(applicant=_applicant(gender=ApplicantGender.FEMALE))
        before = request.version
        with pytest.raises(InvalidAdmissionStateError):
            request.supply_intake_data(gender=ApplicantGender.MALE)
        assert request.version == before


    def test_a_refusal_writes_neither_value(self) -> None:
        """All-or-nothing: the relationship is checked before the gender is
        assigned, so a half-accepted supply cannot exist even in memory."""
        request = _confirmed()
        before = request.version
        with pytest.raises(InvalidAdmissionConfigurationError):
            request.supply_intake_data(
                gender=ApplicantGender.MALE,
                guardian_relationship=AdmissionGuardianRelationship.OTHER,
            )
        assert request.applicant.gender is None
        assert request.guardian_relationship is None
        assert request.version == before


class TestRecordMaterializedStudent:
    def test_it_defaults_to_none(self) -> None:
        assert _create().student_id is None

    def test_it_records_the_reference(self) -> None:
        request = _confirmed()
        before = request.version
        request.record_materialized_student(STUDENT_ID)
        assert request.student_id == STUDENT_ID
        assert request.version == before + 1

    def test_it_is_not_a_transition(self) -> None:
        """§19.4 is exhaustive: materialization adds no state and no edge, so a
        CONFIRMED request that gains its Student is still CONFIRMED."""
        request = _confirmed()
        request.record_materialized_student(STUDENT_ID)
        assert request.status is AdmissionStatus.CONFIRMED
        assert request.pull_status_history() == []
        assert request.pull_events() == []

    def test_the_same_id_again_is_a_no_op(self) -> None:
        """"Exactly one Student after successful materialization" under retry."""
        request = _confirmed()
        request.record_materialized_student(STUDENT_ID)
        before = request.version
        request.record_materialized_student(STUDENT_ID)
        assert request.student_id == STUDENT_ID
        assert request.version == before

    def test_a_different_id_is_refused_not_repointed(self) -> None:
        """Idempotent by refusal, not by overwrite: silently re-pointing the
        reference is exactly the duplicate ACT-01 exists to prevent."""
        request = _confirmed()
        request.record_materialized_student(STUDENT_ID)
        with pytest.raises(InvalidAdmissionStateError) as excinfo:
            request.record_materialized_student(OTHER_STUDENT_ID)
        assert STUDENT_ID in str(excinfo.value)
        assert request.student_id == STUDENT_ID

    @pytest.mark.parametrize("token", ["", "   ", "\t"])
    def test_an_empty_reference_is_refused(self, token: str) -> None:
        request = _confirmed()
        with pytest.raises(InvalidAdmissionConfigurationError):
            request.record_materialized_student(token)
        assert request.student_id is None

    def test_the_gender_cannot_drift_once_a_student_exists(self) -> None:
        """The students row came from this record, so a later supply either
        matches it or is refused — there is no third outcome."""
        request = _confirmed(applicant=_applicant(gender=ApplicantGender.FEMALE))
        request.record_materialized_student(STUDENT_ID)
        request.supply_intake_data(gender=ApplicantGender.FEMALE)
        with pytest.raises(InvalidAdmissionStateError):
            request.supply_intake_data(gender=ApplicantGender.MALE)
        assert request.applicant.gender is ApplicantGender.FEMALE


class TestNothingFabricatesAGender:
    """The mandate's sharpest prohibition, checked structurally rather than by
    example: *"Do NOT introduce a default value. Do NOT infer or fabricate
    gender."*"""

    def test_no_module_names_a_gender(self) -> None:
        """No module in ``app/`` mentions ``ApplicantGender.MALE`` — or any
        other member — so there is nowhere for ``empty -> MALE`` to live. The
        translation to the Student BC's ``Gender`` is value-preserving and
        member-free by construction."""
        offenders = []
        for path in _python_files(APP_ROOT):
            if path.name == "applicant_gender.py":
                continue
            text = path.read_text(encoding="utf-8")
            for member in ApplicantGender:
                if f"ApplicantGender.{member.name}" in text:
                    offenders.append((str(path), member.name))
        assert offenders == []

    def test_no_module_names_a_relationship(self) -> None:
        """Same guard for DECISION 2: nothing may quietly pick ``OTHER`` for a
        guardian whose relationship the operator never gave."""
        offenders = []
        for path in _python_files(APP_ROOT):
            if path.name == "guardian_relationship.py":
                continue
            text = path.read_text(encoding="utf-8")
            for member in AdmissionGuardianRelationship:
                if f"AdmissionGuardianRelationship.{member.name}" in text:
                    offenders.append((str(path), member.name))
        assert offenders == []

    def test_the_scan_would_catch_a_real_default(self) -> None:
        """Negative control: the two scans above can fail."""
        sample = "gender = payload.gender or ApplicantGender.MALE"
        hits = [m.name for m in ApplicantGender if f"ApplicantGender.{m.name}" in sample]
        assert hits == ["MALE"]


class TestContextBoundary:
    """E-1 / ADR-033 §4 — why both value objects re-declare the PG labels
    instead of importing the Student BC's enums."""

    def test_no_admission_domain_module_imports_the_student_bc(self) -> None:
        offenders = [
            str(path)
            for path in _python_files(ADMISSION_DOMAIN)
            if "domains.student" in path.read_text(encoding="utf-8")
        ]
        assert offenders == []

    def test_the_admission_domain_reaches_no_orm_or_session(self) -> None:
        """A gender the aggregate could read out of ``students`` would be an
        inference path; there is no session in here to read one with."""
        forbidden = ("sqlalchemy", "app.db", "app.models", "app.schemas")
        offenders = []
        for path in _python_files(ADMISSION_DOMAIN):
            text = path.read_text(encoding="utf-8")
            for token in forbidden:
                if f"import {token}" in text or f"from {token}" in text:
                    offenders.append((str(path), token))
        assert offenders == []
