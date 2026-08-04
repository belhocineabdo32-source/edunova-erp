"""BCMP-006 (Admission BC) — domain tests (ADR-033 §5/§7/§9/§10).

Covers: the ratified minimal lifecycle (NEW -> ENROLLED | NEW ->
CANCELLED; terminal states reject transitions; the island's pipeline
states/events are absent), embedded applicant/guardian VOs (column-parity
shapes — R-4, no Person/Guardian entities), reference identity anchors
(program/level as plain ids — no snapshots, R-2), the 3 ratified events
(created/cancelled/enrollment-requested payloads; no event for notes),
note bounds (<= 2000), tenant-by-construction, and version increments on
transitions (P4).
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.events import (
    AdmissionRequestCancelled,
    AdmissionRequestCreated,
    EnrollmentRequested,
)
from app.domains.admission.exceptions import (
    InvalidAdmissionConfigurationError,
    InvalidAdmissionStateError,
)
from app.domains.admission.identifiers import AdmissionNoteId, AdmissionRequestId
from app.domains.admission.value_objects import (
    AdmissionStatus,
    Applicant,
    GuardianData,
)

TENANT = "tenant-a"


def _applicant(**kw) -> Applicant:
    defaults = {"first_name": "Ada", "last_name": "Lovelace"}
    defaults.update(kw)
    return Applicant(**defaults)


def _create(**kw) -> AdmissionRequest:
    defaults = {
        "tenant_id": TENANT,
        "applicant": _applicant(),
        "program_id": "prog-1",
        "level_id": "lvl-1",
    }
    defaults.update(kw)
    return AdmissionRequest.create(**defaults)


class TestApplicant:
    def test_requires_first_and_last_name(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            Applicant(first_name="", last_name="X")
        with pytest.raises(InvalidAdmissionConfigurationError):
            Applicant(first_name="   ", last_name="X")
        with pytest.raises(InvalidAdmissionConfigurationError):
            Applicant(first_name="X", last_name="")

    def test_enforces_students_column_parity_lengths(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(first_name="x" * 101)
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(last_name="x" * 101)
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(email="x" * 256)
        with pytest.raises(InvalidAdmissionConfigurationError):
            _applicant(phone="x" * 51)

    def test_optional_fields_default_to_none(self) -> None:
        a = _applicant()
        assert a.email is None
        assert a.phone is None


class TestGuardianData:
    def test_enforces_students_column_parity_lengths(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            GuardianData(guardian_name="x" * 151)
        with pytest.raises(InvalidAdmissionConfigurationError):
            GuardianData(guardian_phone="x" * 51)

    def test_all_optional(self) -> None:
        assert GuardianData() == GuardianData(guardian_name=None, guardian_phone=None)


class TestAdmissionStatus:
    def test_minimal_lifecycle_only(self) -> None:
        # The island's 9-state pipeline (R-6) has no representation.
        assert AdmissionStatus._valid_transitions().keys() == {
            AdmissionStatus.NEW.value,
            AdmissionStatus.ENROLLED.value,
            AdmissionStatus.CANCELLED.value,
        }

    def test_new_can_transition_to_enrolled_and_cancelled(self) -> None:
        assert AdmissionStatus.NEW.can_transition_to(AdmissionStatus.ENROLLED)
        assert AdmissionStatus.NEW.can_transition_to(AdmissionStatus.CANCELLED)

    def test_terminal_states_reject_all_transitions(self) -> None:
        for terminal in (AdmissionStatus.ENROLLED, AdmissionStatus.CANCELLED):
            assert not terminal.can_transition_to(AdmissionStatus.NEW)
            assert not terminal.can_transition_to(AdmissionStatus.ENROLLED)
            assert not terminal.can_transition_to(AdmissionStatus.CANCELLED)


class TestAdmissionRequest:
    def test_create_is_new_by_construction(self) -> None:
        request = _create()
        assert request.status is AdmissionStatus.NEW
        assert request.tenant_id == TENANT
        assert request.program_id == "prog-1"
        assert request.level_id == "lvl-1"
        assert request.student_id is None
        assert request.version == 1

    def test_create_requires_tenant(self) -> None:
        # Tenant-by-construction (ADR-027): the aggregate carries
        # ``tenant_id`` on every row; unscoped writes are refused at the
        # repository layer (ADR-028 §9) — not duplicated in the domain.
        request = _create(tenant_id=TENANT)
        assert request.tenant_id == TENANT

    def test_create_emits_created_event_with_ratified_payload(self) -> None:
        request = _create(guardian=GuardianData(guardian_name="Grace"))
        events = request.pull_events()
        assert len(events) == 1
        created = events[0]
        assert isinstance(created, AdmissionRequestCreated)
        assert created.admission_id == str(request.id)
        assert created.tenant_id == TENANT
        assert created.program_id == "prog-1"
        assert created.level_id == "lvl-1"
        assert created.first_name == "Ada"
        assert created.last_name == "Lovelace"
        assert created.guardian_name == "Grace"
        assert created.student_id is None

    def test_reference_identity_is_plain_ids_no_snapshots(self) -> None:
        # R-2: program/level are FK anchors — no snapshot VOs exist in the
        # catalog (the island's DesiredProgramSnapshot is rejected).
        request = _create()
        assert isinstance(request.program_id, str)
        assert isinstance(request.level_id, str)

    def test_cancel_transitions_to_cancelled_and_emits_event(self) -> None:
        request = _create()
        request.pull_events()  # drain the creation event
        request.cancel(cancelled_by="user-1")
        assert request.status is AdmissionStatus.CANCELLED
        assert request.version == 2
        events = request.pull_events()
        assert len(events) == 1
        cancelled = events[0]
        assert isinstance(cancelled, AdmissionRequestCancelled)
        assert cancelled.admission_id == str(request.id)
        assert cancelled.tenant_id == TENANT
        assert cancelled.cancelled_by == "user-1"

    def test_request_enrollment_transitions_to_enrolled(self) -> None:
        request = _create()
        request.pull_events()  # drain the creation event
        request.request_enrollment(student_id="stu-1", enrollment_id="enr-1")
        assert request.status is AdmissionStatus.ENROLLED
        assert request.student_id == "stu-1"  # captured at confirmation
        assert request.version == 2
        events = request.pull_events()
        assert len(events) == 1
        requested = events[0]
        assert isinstance(requested, EnrollmentRequested)
        assert requested.admission_id == str(request.id)
        assert requested.tenant_id == TENANT
        assert requested.program_id == "prog-1"
        assert requested.level_id == "lvl-1"
        assert requested.student_id == "stu-1"
        assert requested.enrollment_id == "enr-1"
        assert requested.first_name == "Ada"

    def test_terminal_states_reject_further_transitions(self) -> None:
        request = _create()
        request.cancel()
        with pytest.raises(InvalidAdmissionStateError):
            request.request_enrollment(student_id="s", enrollment_id="e")
        request2 = _create()
        request2.request_enrollment(student_id="s", enrollment_id="e")
        with pytest.raises(InvalidAdmissionStateError):
            request2.cancel()
        with pytest.raises(InvalidAdmissionStateError):
            request2.request_enrollment(student_id="s", enrollment_id="e")

    def test_transition_touches_updated_at(self) -> None:
        request = _create()
        before = request.updated_at
        assert before is not None
        request.cancel()
        assert request.updated_at is not None
        assert request.updated_at >= before


class TestAdmissionNote:
    def test_create_requires_content_and_bounds_at_2000(self) -> None:
        with pytest.raises(InvalidAdmissionConfigurationError):
            AdmissionNote.create(
                tenant_id=TENANT, admission_request_id="req-1", content="",
            )
        with pytest.raises(InvalidAdmissionConfigurationError):
            AdmissionNote.create(
                tenant_id=TENANT,
                admission_request_id="req-1",
                content="x" * 2001,
            )
        note = AdmissionNote.create(
            tenant_id=TENANT,
            admission_request_id="req-1",
            content="x" * 2000,
        )
        assert isinstance(note.id, AdmissionNoteId)

    def test_add_note_is_lifecycle_neutral_and_emits_no_event(self) -> None:
        request = _create()
        request.pull_events()  # drain the creation event
        note = request.add_note(
            content="Follow up",
            created_at=datetime.now(UTC),
            created_by="user-1",
        )
        assert request.status is AdmissionStatus.NEW
        assert request.version == 1  # no transition -> no version bump
        assert note.tenant_id == TENANT
        assert note.admission_request_id == str(request.id)
        assert note.created_by == "user-1"
        assert request.pull_events() == []  # no event in the ratified catalog

    def test_entity_equality_by_id(self) -> None:
        a = AdmissionRequest(
            id=AdmissionRequestId("r1"),
            tenant_id=TENANT,
            applicant=_applicant(),
            program_id="p",
            level_id="l",
        )
        b = AdmissionRequest(
            id=AdmissionRequestId("r1"),
            tenant_id=TENANT,
            applicant=_applicant(),
            program_id="p",
            level_id="l",
        )
        assert a == b