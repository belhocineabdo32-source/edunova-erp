from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.entities.contact_attempt import ContactAttempt
from app.domains.admission.entities.guardian import Guardian
from app.domains.admission.entities.person import Person
from app.domains.admission.events.admission_pipeline_entered import (
    AdmissionPipelineEntered,
)
from app.domains.admission.events.enrollment_requested import EnrollmentRequested
from app.domains.admission.events.parent_contact_scheduled import (
    ParentContactScheduled,
)
from app.domains.admission.events.parent_contacted import ParentContacted
from app.domains.admission.events.preliminary_registration_created import (
    PreliminaryRegistrationCreated,
)
from app.domains.admission.events.registration_cancelled import RegistrationCancelled
from app.domains.admission.events.registration_confirmed import RegistrationConfirmed
from app.domains.admission.events.registration_deferred import RegistrationDeferred
from app.domains.admission.exceptions import InvalidAdmissionStateError
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.desired_level import DesiredLevel
from app.domains.admission.value_objects.desired_program import DesiredProgram
from app.domains.admission.value_objects.guardian_information import (
    GuardianInformation,
)
from app.domains.admission.value_objects.phone_number import PhoneNumber
from app.domains.admission.value_objects.preferred_schedule import PreferredSchedule
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.identifier import UserId

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def person() -> Person:
    return Person(id=uuid4(), first_name="John", last_name="Doe", email="john@test.com", phone="+213555123456")


@pytest.fixture
def desired_program() -> DesiredProgram:
    return DesiredProgram(program_code="ENG", program_name="English")


@pytest.fixture
def request_id() -> str:
    return "req-001"


@pytest.fixture
def admission_request(person, desired_program, request_id) -> AdmissionRequest:
    return AdmissionRequest(
        id=request_id,
        person=person,
        desired_program=desired_program,
    )


# ---------------------------------------------------------------------------
# Value Object Tests
# ---------------------------------------------------------------------------


class TestPhoneNumber:
    def test_creates_valid_phone(self) -> None:
        phone = PhoneNumber(value="+213 555 123 456")
        assert phone.value == "+213555123456"

    def test_rejects_empty(self) -> None:
        with pytest.raises(ValueError, match="must not be empty"):
            PhoneNumber(value="")

    def test_rejects_invalid_format(self) -> None:
        with pytest.raises(ValueError, match="Invalid phone number format"):
            PhoneNumber(value="abc")

    def test_equality(self) -> None:
        assert PhoneNumber(value="+213555123456") == PhoneNumber(value="+213 555 123 456")
        assert PhoneNumber(value="+213555123456") != PhoneNumber(value="+213555654321")

    def test_str_representation(self) -> None:
        phone = PhoneNumber(value="+213555123456")
        assert str(phone) == "+213555123456"


class TestGuardianInformation:
    def test_creates_valid_guardian(self) -> None:
        info = GuardianInformation(
            full_name="Jane Doe", relationship="Mother", phone="+213555789012", email="jane@test.com"
        )
        assert info.full_name == "Jane Doe"
        assert info.relationship == "Mother"

    def test_rejects_empty_full_name(self) -> None:
        with pytest.raises(ValueError, match="full_name"):
            GuardianInformation(full_name="", relationship="Father", phone="+213555789012", email="p@test.com")

    def test_equality(self) -> None:
        a = GuardianInformation(full_name="Jane", relationship="Mother", phone="+213555789012", email="j@t.com")
        b = GuardianInformation(full_name="Jane", relationship="Mother", phone="+213555789012", email="j@t.com")
        c = GuardianInformation(full_name="John", relationship="Father", phone="+213555789012", email="jo@t.com")
        assert a == b
        assert a != c


class TestDesiredProgram:
    def test_creates_valid(self) -> None:
        dp = DesiredProgram(program_code="ENG", program_name="English")
        assert dp.program_code == "ENG"
        assert dp.program_name == "English"

    def test_rejects_empty_code(self) -> None:
        with pytest.raises(ValueError, match="program_code"):
            DesiredProgram(program_code="", program_name="English")

    def test_rejects_empty_name(self) -> None:
        with pytest.raises(ValueError, match="program_name"):
            DesiredProgram(program_code="ENG", program_name="")

    def test_equality(self) -> None:
        assert DesiredProgram(program_code="ENG", program_name="English") == DesiredProgram(program_code="ENG", program_name="English")
        assert DesiredProgram(program_code="ENG", program_name="English") != DesiredProgram(program_code="FR", program_name="French")


class TestDesiredLevel:
    def test_creates_valid(self) -> None:
        dl = DesiredLevel(level_code="A1", level_name="Beginner")
        assert dl.level_code == "A1"
        assert dl.level_name == "Beginner"

    def test_rejects_empty_code(self) -> None:
        with pytest.raises(ValueError, match="level_code"):
            DesiredLevel(level_code="", level_name="Beginner")

    def test_equality(self) -> None:
        assert DesiredLevel(level_code="A1", level_name="Beginner") == DesiredLevel(level_code="A1", level_name="Beginner")


class TestPreferredSchedule:
    def test_creates_valid(self) -> None:
        ps = PreferredSchedule(days=("MON", "WED"), time_slot="09:00-11:00")
        assert ps.days == ("MON", "WED")
        assert ps.time_slot == "09:00-11:00"

    def test_rejects_empty_days(self) -> None:
        with pytest.raises(ValueError, match="days"):
            PreferredSchedule(days=(), time_slot="09:00-11:00")

    def test_rejects_empty_time_slot(self) -> None:
        with pytest.raises(ValueError, match="time_slot"):
            PreferredSchedule(days=("MON",), time_slot="")

    def test_immutable(self) -> None:
        ps = PreferredSchedule(days=("MON",), time_slot="09:00")
        with pytest.raises(Exception):
            ps.days = ("TUE",)  # type: ignore[misc]

    def test_equality(self) -> None:
        a = PreferredSchedule(days=("MON", "WED"), time_slot="09:00-11:00")
        b = PreferredSchedule(days=("MON", "WED"), time_slot="09:00-11:00")
        assert a == b


class TestAdmissionStatus:
    def test_can_transition_new_to_waiting(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.NEW, AdmissionStatus.WAITING)

    def test_can_transition_waiting_to_contact_scheduled(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.WAITING, AdmissionStatus.CONTACT_SCHEDULED)

    def test_can_transition_contact_scheduled_to_contacted(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.CONTACT_SCHEDULED, AdmissionStatus.CONTACTED)

    def test_can_transition_contacted_to_confirmed(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.CONTACTED, AdmissionStatus.CONFIRMED)

    def test_can_transition_contacted_to_deferred(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.CONTACTED, AdmissionStatus.DEFERRED)

    def test_can_transition_contacted_to_declined(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.CONTACTED, AdmissionStatus.DECLINED)

    def test_can_transition_confirmed_to_enrolled(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.CONFIRMED, AdmissionStatus.ENROLLED)

    def test_can_cancel_from_any_non_terminal(self) -> None:
        for status in [AdmissionStatus.NEW, AdmissionStatus.WAITING, AdmissionStatus.CONTACT_SCHEDULED,
                       AdmissionStatus.CONTACTED, AdmissionStatus.DEFERRED, AdmissionStatus.CONFIRMED]:
            assert AdmissionStatus.can_transition_to(status, AdmissionStatus.CANCELLED), f"Cannot cancel from {status}"

    def test_can_requeue_from_contacted(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.CONTACTED, AdmissionStatus.WAITING)

    def test_can_requeue_from_deferred(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.DEFERRED, AdmissionStatus.WAITING)

    def test_can_reschedule_from_contact_scheduled(self) -> None:
        assert AdmissionStatus.can_transition_to(AdmissionStatus.CONTACT_SCHEDULED, AdmissionStatus.WAITING)

    def test_terminal_states_have_no_outgoing(self) -> None:
        for status in [AdmissionStatus.DECLINED, AdmissionStatus.CANCELLED, AdmissionStatus.ENROLLED]:
            assert not AdmissionStatus.can_transition_to(status, AdmissionStatus.NEW)

    def test_invalid_transition(self) -> None:
        assert not AdmissionStatus.can_transition_to(AdmissionStatus.NEW, AdmissionStatus.ENROLLED)

    def test_valid_statuses_returns_all(self) -> None:
        statuses = AdmissionStatus.valid_statuses()
        assert AdmissionStatus.NEW in statuses
        assert AdmissionStatus.ENROLLED in statuses
        assert len(statuses) == 9


# ---------------------------------------------------------------------------
# Entity Tests
# ---------------------------------------------------------------------------


class TestPerson:
    def test_creates_person(self, person: Person) -> None:
        assert person.first_name == "John"
        assert person.last_name == "Doe"
        assert isinstance(person.id, UUID)

    def test_entity_equality(self) -> None:
        pid = uuid4()
        a = Person(id=pid, first_name="John", last_name="Doe")
        b = Person(id=pid, first_name="John", last_name="Doe")
        assert a == b

    def test_entity_inequality(self) -> None:
        a = Person(id=uuid4(), first_name="John")
        b = Person(id=uuid4(), first_name="John")
        assert a != b


class TestGuardian:
    def test_creates_guardian(self) -> None:
        g = Guardian(id=uuid4(), full_name="Jane Doe", relationship="Mother", phone="+213555789012", email="j@t.com")
        assert g.full_name == "Jane Doe"
        assert g.relationship == "Mother"


class TestContactAttempt:
    def test_creates_contact_attempt(self) -> None:
        now = datetime.now(timezone.utc)
        ca = ContactAttempt(id=uuid4(), attempted_at=now, result="Reached", notes="Spoke to parent")
        assert ca.result == "Reached"
        assert ca.attempted_at == now

    def test_default_values(self) -> None:
        ca = ContactAttempt(id=uuid4())
        assert ca.result == ""
        assert ca.notes == ""
        assert ca.attempted_at is None


class TestAdmissionNote:
    def test_creates_note(self) -> None:
        now = datetime.now(timezone.utc)
        audit = AuditInfo(created_at=now, created_by=UserId("Agent-001"))
        note = AdmissionNote(id=uuid4(), content="Test note", audit_info=audit)
        assert note.content == "Test note"
        assert note.audit_info is not None
        assert note.audit_info.created_by == UserId("Agent-001")

    def test_default_values(self) -> None:
        note = AdmissionNote(id=uuid4())
        assert note.content == ""
        assert note.audit_info is None


# ---------------------------------------------------------------------------
# Aggregate Root Tests — AdmissionRequest
# ---------------------------------------------------------------------------


class TestAdmissionRequestCreation:
    def test_create_request(self, person: Person, desired_program: DesiredProgram) -> None:
        request = AdmissionRequest.create(person=person, desired_program=desired_program)
        assert request.person == person
        assert request.desired_program == desired_program
        assert request.status == AdmissionStatus.NEW
        assert len(request.contact_attempts) == 0
        assert len(request.notes) == 0
        assert request.version == 1

    def test_create_with_optional_fields(self, person: Person, desired_program: DesiredProgram) -> None:
        guardian = Guardian(id=uuid4(), full_name="Jane", relationship="Mother")
        dl = DesiredLevel(level_code="A1", level_name="Beginner")
        ps = PreferredSchedule(days=("SAT",), time_slot="09:00-12:00")
        request = AdmissionRequest.create(
            person=person,
            desired_program=desired_program,
            desired_level=dl,
            preferred_schedule=ps,
            guardian=guardian,
            source="phone",
        )
        assert request.desired_level == dl
        assert request.preferred_schedule == ps
        assert request.guardian == guardian
        assert request.source == "phone"

    def test_create_emits_preliminary_registration_created(self, person: Person, desired_program: DesiredProgram) -> None:
        request = AdmissionRequest.create(person=person, desired_program=desired_program)
        events = request.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, PreliminaryRegistrationCreated)
        assert event.student_name == "John Doe"
        assert event.program_code == "ENG"

    def test_create_with_custom_id(self, person: Person, desired_program: DesiredProgram) -> None:
        request = AdmissionRequest.create(person=person, desired_program=desired_program, request_id="custom-id")
        assert request.id == "custom-id"

    def test_create_uses_person_name_as_is(self) -> None:
        p = Person(id=uuid4(), first_name="John", last_name="Doe")
        dp = DesiredProgram(program_code="ENG", program_name="English")
        request = AdmissionRequest.create(person=p, desired_program=dp)
        events = request.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, PreliminaryRegistrationCreated)
        assert event.student_name == "John Doe"


class TestQueue:
    def test_queue_transitions_to_waiting(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        assert admission_request.status == AdmissionStatus.WAITING

    def test_queue_emits_admission_pipeline_entered(self, admission_request: AdmissionRequest) -> None:
        admission_request.pull_events()
        admission_request.queue()
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AdmissionPipelineEntered)
        assert events[0].request_id == "req-001"

    def test_queue_increments_version(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        assert admission_request.version == 2

    def test_cannot_queue_from_waiting(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        with pytest.raises(InvalidAdmissionStateError, match="WAITING"):
            admission_request.queue()


class TestScheduleContact:
    def test_schedule_contact(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        now = datetime.now(timezone.utc)
        admission_request.schedule_contact(scheduled_at=now, scheduled_by="Agent-001")
        assert admission_request.status == AdmissionStatus.CONTACT_SCHEDULED

    def test_schedule_contact_emits_event(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        admission_request.pull_events()
        now = datetime.now(timezone.utc)
        admission_request.schedule_contact(scheduled_at=now, scheduled_by="Agent-001")
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], ParentContactScheduled)
        assert events[0].scheduled_by == "Agent-001"

    def test_cannot_schedule_from_new(self, admission_request: AdmissionRequest) -> None:
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")


class TestRecordContact:
    def test_record_contact(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        now = datetime.now(timezone.utc)
        admission_request.schedule_contact(scheduled_at=now, scheduled_by="Agent")
        admission_request.record_contact(result="Reached", contacted_by="Agent")
        assert admission_request.status == AdmissionStatus.CONTACTED

    def test_record_contact_emits_event(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        admission_request.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
        admission_request.pull_events()
        admission_request.record_contact(result="Reached", contacted_by="Agent")
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], ParentContacted)
        assert events[0].result == "Reached"

    def test_record_contact_adds_attempt(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        admission_request.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
        admission_request.record_contact(result="Reached", contacted_by="Agent")
        assert len(admission_request.contact_attempts) == 1
        assert admission_request.contact_attempts[0].result == "Reached"

    def test_cannot_record_contact_from_new(self, admission_request: AdmissionRequest) -> None:
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.record_contact(result="Reached", contacted_by="Agent")

    def test_increments_version(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        admission_request.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
        admission_request.record_contact(result="Reached", contacted_by="Agent")
        assert admission_request.version == 4


class TestConfirm:
    def test_confirm(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.confirm(confirmed_by="Agent")
        assert admission_request.status == AdmissionStatus.CONFIRMED

    def test_confirm_emits_event(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.pull_events()
        admission_request.confirm(confirmed_by="Agent")
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], RegistrationConfirmed)
        assert events[0].confirmed_by == "Agent"

    def test_cannot_confirm_from_new(self, admission_request: AdmissionRequest) -> None:
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.confirm(confirmed_by="Agent")


class TestDefer:
    def test_defer(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.defer(reason="Need documents")
        assert admission_request.status == AdmissionStatus.DEFERRED

    def test_defer_emits_event(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.pull_events()
        future = datetime.now(timezone.utc) + timedelta(days=30)
        admission_request.defer(reason="Need documents", defer_until=future)
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], RegistrationDeferred)
        assert events[0].reason == "Need documents"
        assert events[0].defer_until == future


class TestDecline:
    def test_decline(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.decline(reason="Not interested")
        assert admission_request.status == AdmissionStatus.DECLINED

    def test_decline_emits_cancelled_event(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.pull_events()
        admission_request.decline(reason="Not interested")
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], RegistrationCancelled)
        assert events[0].reason == "Not interested"


class TestCancel:
    def test_cancel_from_new(self, admission_request: AdmissionRequest) -> None:
        admission_request.cancel(reason="Withdrawn")
        assert admission_request.status == AdmissionStatus.CANCELLED

    def test_cancel_from_waiting(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        admission_request.cancel(reason="Withdrawn")
        assert admission_request.status == AdmissionStatus.CANCELLED

    def test_cancel_from_contacted(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.cancel(reason="Withdrawn")
        assert admission_request.status == AdmissionStatus.CANCELLED

    def test_cancel_from_confirmed(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.confirm(confirmed_by="Agent")
        admission_request.cancel(reason="Withdrawn")
        assert admission_request.status == AdmissionStatus.CANCELLED

    def test_cancel_from_deferred(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.defer(reason="Need documents")
        admission_request.cancel(reason="Withdrawn")
        assert admission_request.status == AdmissionStatus.CANCELLED

    def test_cancel_emits_event(self, admission_request: AdmissionRequest) -> None:
        admission_request.pull_events()
        admission_request.cancel(reason="Withdrawn")
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], RegistrationCancelled)
        assert events[0].reason == "Withdrawn"

    def test_cannot_cancel_terminal_states(self, admission_request: AdmissionRequest) -> None:
        admission_request.cancel(reason="Withdrawn")  # now CANCELLED
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.cancel(reason="Again")


class TestRequeue:
    def test_requeue_from_contacted(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.requeue()
        assert admission_request.status == AdmissionStatus.WAITING

    def test_requeue_from_deferred(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.defer(reason="Need docs")
        admission_request.requeue()
        assert admission_request.status == AdmissionStatus.WAITING

    def test_requeue_emits_event(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.pull_events()
        admission_request.requeue()
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AdmissionPipelineEntered)

    def test_requeue_from_new_transitions_to_waiting(self, admission_request: AdmissionRequest) -> None:
        admission_request.requeue()
        assert admission_request.status == AdmissionStatus.WAITING


class TestReschedule:
    def test_reschedule(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        admission_request.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
        admission_request.reschedule()
        assert admission_request.status == AdmissionStatus.WAITING

    def test_reschedule_emits_event(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        admission_request.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
        admission_request.pull_events()
        admission_request.reschedule()
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AdmissionPipelineEntered)


class TestEnrollment:
    def test_request_enrollment(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.confirm(confirmed_by="Agent")
        admission_request.request_enrollment(enrolled_by="Admin")
        assert admission_request.status == AdmissionStatus.ENROLLED

    def test_request_enrollment_emits_event(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.confirm(confirmed_by="Agent")
        admission_request.pull_events()
        future = datetime.now(timezone.utc) + timedelta(days=7)
        admission_request.request_enrollment(enrolled_by="Admin", target_date=future)
        events = admission_request.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentRequested)
        assert events[0].enrolled_by == "Admin"

    def test_cannot_enroll_from_new(self, admission_request: AdmissionRequest) -> None:
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.request_enrollment(enrolled_by="Admin")


class TestAddNote:
    def test_add_note(self, admission_request: AdmissionRequest) -> None:
        now = datetime.now(timezone.utc)
        note = admission_request.add_note(content="Test", created_at=now, created_by=UserId("Agent"))
        assert len(admission_request.notes) == 1
        assert admission_request.notes[0].content == "Test"
        assert note.id is not None

    def test_add_note_from_any_state(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.cancel(reason="Withdrawn")
        now = datetime.now(timezone.utc)
        note = admission_request.add_note(content="Final note", created_at=now, created_by=UserId("Agent"))
        assert note.content == "Final note"
        assert len(admission_request.notes) == 1


class TestAddContactAttempt:
    def test_add_contact_attempt(self, admission_request: AdmissionRequest) -> None:
        attempt = ContactAttempt(id=uuid4(), result="No answer")
        admission_request.add_contact_attempt(attempt)
        assert len(admission_request.contact_attempts) == 1
        assert admission_request.contact_attempts[0].result == "No answer"

    def test_contact_attempt_does_not_change_status(self, admission_request: AdmissionRequest) -> None:
        assert admission_request.status == AdmissionStatus.NEW
        attempt = ContactAttempt(id=uuid4(), result="No answer")
        admission_request.add_contact_attempt(attempt)
        assert admission_request.status == AdmissionStatus.NEW


class TestEventCollection:
    def test_pull_events_clears_list(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        admission_request.pull_events()
        assert len(admission_request.pull_events()) == 0

    def test_multiple_events_collected(self, admission_request: AdmissionRequest) -> None:
        admission_request.pull_events()
        admission_request.queue()
        admission_request.cancel(reason="Test")
        events = admission_request.pull_events()
        assert len(events) == 2

    def test_events_have_aggregate_id(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        events = admission_request.pull_events()
        for event in events:
            assert event.aggregate_id == "req-001"
            assert event.aggregate_type == "AdmissionRequest"

    def test_event_to_dict(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        events = admission_request.pull_events()
        d = events[0].to_dict()
        assert d["aggregate_id"] == "req-001"
        assert d["aggregate_type"] == "AdmissionRequest"


class TestVersion:
    def test_starts_at_one(self, admission_request: AdmissionRequest) -> None:
        assert admission_request.version == 1

    def test_increments_on_each_mutation(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        v1 = admission_request.version
        admission_request.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
        assert admission_request.version == v1 + 1

    def test_add_note_does_not_increment_version(self, admission_request: AdmissionRequest) -> None:
        v0 = admission_request.version
        now = datetime.now(timezone.utc)
        admission_request.add_note(content="Note", created_at=now, created_by=UserId("Agent"))
        assert admission_request.version == v0


# ---------------------------------------------------------------------------
# Invalid Transition Tests
# ---------------------------------------------------------------------------


class TestInvalidTransitions:
    def test_cannot_queue_twice(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.queue()

    def test_cannot_schedule_from_new(self, admission_request: AdmissionRequest) -> None:
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")

    def test_cannot_confirm_from_new(self, admission_request: AdmissionRequest) -> None:
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.confirm(confirmed_by="Agent")

    def test_cannot_defer_from_new(self, admission_request: AdmissionRequest) -> None:
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.defer(reason="No reason")

    def test_cannot_decline_from_new(self, admission_request: AdmissionRequest) -> None:
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.decline(reason="No")

    def test_cannot_enroll_from_new(self, admission_request: AdmissionRequest) -> None:
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.request_enrollment(enrolled_by="Admin")

    def test_requeue_from_new_is_allowed(self, admission_request: AdmissionRequest) -> None:
        admission_request.requeue()
        assert admission_request.status == AdmissionStatus.WAITING

    def test_cannot_decline_from_waiting(self, admission_request: AdmissionRequest) -> None:
        admission_request.queue()
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.decline(reason="No")

    def test_cannot_confirm_after_cancel(self, admission_request: AdmissionRequest) -> None:
        admission_request.cancel(reason="Withdrawn")
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.confirm(confirmed_by="Agent")

    def test_state_is_terminal_after_cancel(self, admission_request: AdmissionRequest) -> None:
        admission_request.cancel(reason="Withdrawn")
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.queue()

    def test_state_is_terminal_after_decline(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.decline(reason="Not interested")
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.queue()

    def test_state_is_terminal_after_enroll(self, admission_request: AdmissionRequest) -> None:
        _move_to_contacted(admission_request)
        admission_request.confirm(confirmed_by="Agent")
        admission_request.request_enrollment(enrolled_by="Admin")
        with pytest.raises(InvalidAdmissionStateError):
            admission_request.queue()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _move_to_contacted(req: AdmissionRequest) -> None:
    req.queue()
    req.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
    req.record_contact(result="Reached", contacted_by="Agent")
