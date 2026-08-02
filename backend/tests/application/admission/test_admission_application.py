from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import Mock, create_autospec
from uuid import uuid4

import pytest

from app.application.admission.commands import (
    AddAdmissionNoteCommand,
    CancelAdmissionRequestCommand,
    ConfirmRegistrationCommand,
    CreateAdmissionRequestCommand,
    DeclineRegistrationCommand,
    DeferRegistrationCommand,
    QueueAdmissionRequestCommand,
    RecordContactCommand,
    RequestEnrollmentCommand,
    RequeueAdmissionRequestCommand,
    RescheduleContactCommand,
    ScheduleContactCommand,
)
from app.application.admission.handlers import (
    AddAdmissionNoteHandler,
    CancelAdmissionRequestHandler,
    ConfirmRegistrationHandler,
    CreateAdmissionRequestHandler,
    DeclineRegistrationHandler,
    DeferRegistrationHandler,
    GetAdmissionRequestByIdHandler,
    ListAdmissionRequestsByStatusHandler,
    ListAdmissionRequestsHandler,
    QueueAdmissionRequestHandler,
    RecordContactHandler,
    RequestEnrollmentHandler,
    RequeueAdmissionRequestHandler,
    RescheduleContactHandler,
    ScheduleContactHandler,
)
from app.application.admission.queries import (
    GetAdmissionRequestByIdQuery,
    ListAdmissionRequestsByStatusQuery,
    ListAdmissionRequestsQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.entities.person import Person
from app.domains.admission.events import PreliminaryRegistrationCreated
from app.domains.admission.repositories import AdmissionRepository
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.desired_program import DesiredProgram


class InMemoryAdmissionRepository(AdmissionRepository):
    def __init__(self) -> None:
        self._store: dict[str, AdmissionRequest] = {}

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, request: AdmissionRequest) -> None:
        self._store[request.id] = request

    def get_by_id(self, request_id: str) -> AdmissionRequest | None:
        return self._store.get(request_id)

    def exists_by_id(self, id: str) -> bool:
        return id in self._store

    def update(self, request: AdmissionRequest) -> None:
        self._store[request.id] = request

    def list_by_status(self, status: str) -> list[AdmissionRequest]:
        return [r for r in self._store.values() if r.status == status]

    def exists_by_person_email(self, email: str) -> bool:
        return any(r.person.email == email for r in self._store.values())

    def list_all(self) -> list[AdmissionRequest]:
        return list(self._store.values())

    def get(self, object_id: str) -> AdmissionRequest | None:
        return self._store.get(object_id)

    def remove(self, obj: AdmissionRequest) -> None:
        self._store.pop(obj.id, None)

    def exists(self, **filters: object) -> bool:
        return False


@pytest.fixture
def repo() -> InMemoryAdmissionRepository:
    return InMemoryAdmissionRepository()


@pytest.fixture
def uow() -> Mock:
    return create_autospec(UnitOfWork)


@pytest.fixture
def event_publisher() -> Mock:
    return Mock()


# ---------------------------------------------------------------------------
# CreateAdmissionRequestCommand
# ---------------------------------------------------------------------------


class TestCreateAdmissionRequestHandler:
    def test_creates_request(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = CreateAdmissionRequestHandler(repo, uow, event_publisher)
        command = CreateAdmissionRequestCommand(
            person_first_name="John",
            person_last_name="Doe",
            person_email="john@test.com",
            person_phone="+213555123456",
            desired_program_code="ENG",
            desired_program_name="English",
            source="walk_in",
        )
        result = handler.handle(command)
        assert result.is_success
        dto = result.unwrap()
        assert dto.person_first_name == "John"
        assert dto.person_last_name == "Doe"
        assert dto.desired_program_code == "ENG"
        assert dto.status == AdmissionStatus.NEW
        uow.commit.assert_called_once()

    def test_publishes_events(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = CreateAdmissionRequestHandler(repo, uow, event_publisher)
        command = CreateAdmissionRequestCommand(
            person_first_name="Jane",
            person_last_name="Doe",
            person_email="jane@test.com",
            person_phone="+213555654321",
            desired_program_code="FR",
            desired_program_name="French",
        )
        handler.handle(command)
        event_publisher.publish_many.assert_called_once()
        events = event_publisher.publish_many.call_args[0][0]
        assert len(events) == 1
        assert isinstance(events[0], PreliminaryRegistrationCreated)

    def test_rejects_empty_program_code(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = CreateAdmissionRequestHandler(repo, uow, event_publisher)
        command = CreateAdmissionRequestCommand(
            person_first_name="John",
            person_last_name="Doe",
            person_email="j@t.com",
            person_phone="+213555123456",
            desired_program_code="",
            desired_program_name="",
        )
        result = handler.handle(command)
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "VALIDATION"
        uow.commit.assert_not_called()


# ---------------------------------------------------------------------------
# Lifecycle Command Handlers
# ---------------------------------------------------------------------------


def _create_request(repo: InMemoryAdmissionRepository, request_id: str | None = None) -> str:
    person = Person(id=uuid4(), first_name="John", last_name="Doe", email="j@t.com", phone="+213555123456")
    dp = DesiredProgram(program_code="ENG", program_name="English")
    request = AdmissionRequest.create(person=person, desired_program=dp, request_id=request_id)
    request.pull_events()
    repo.add(request)
    return request.id


def _get(repo: InMemoryAdmissionRepository, rid: str) -> AdmissionRequest:
    req = repo.get_by_id(rid)
    assert req is not None
    return req


class TestQueueAdmissionRequestHandler:
    def test_queues_request(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        handler = QueueAdmissionRequestHandler(repo, uow, event_publisher)
        result = handler.handle(QueueAdmissionRequestCommand(request_id=rid))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.WAITING
        uow.commit.assert_called_once()

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = QueueAdmissionRequestHandler(repo, uow, event_publisher)
        result = handler.handle(QueueAdmissionRequestCommand(request_id="missing"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


class TestScheduleContactHandler:
    def test_schedules_contact(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        _get(repo, rid).queue()
        handler = ScheduleContactHandler(repo, uow, event_publisher)
        result = handler.handle(ScheduleContactCommand(
            request_id=rid, scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent"
        ))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.CONTACT_SCHEDULED

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = ScheduleContactHandler(repo, uow, event_publisher)
        result = handler.handle(ScheduleContactCommand(
            request_id="missing", scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent"
        ))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


class TestRecordContactHandler:
    def test_records_contact(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        req = _get(repo, rid)
        req.queue()
        req.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
        handler = RecordContactHandler(repo, uow, event_publisher)
        result = handler.handle(RecordContactCommand(request_id=rid, result="Reached", contacted_by="Agent"))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.CONTACTED

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = RecordContactHandler(repo, uow, event_publisher)
        result = handler.handle(RecordContactCommand(request_id="missing", result="Reached", contacted_by="Agent"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


class TestConfirmRegistrationHandler:
    def test_confirms(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        _move_to_contacted(repo, rid)
        handler = ConfirmRegistrationHandler(repo, uow, event_publisher)
        result = handler.handle(ConfirmRegistrationCommand(request_id=rid, confirmed_by="Agent"))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.CONFIRMED

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = ConfirmRegistrationHandler(repo, uow, event_publisher)
        result = handler.handle(ConfirmRegistrationCommand(request_id="missing", confirmed_by="Agent"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"

    def test_rejects_from_new(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        handler = ConfirmRegistrationHandler(repo, uow, event_publisher)
        result = handler.handle(ConfirmRegistrationCommand(request_id=rid, confirmed_by="Agent"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "INVALID_STATE"


class TestDeferRegistrationHandler:
    def test_defers(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        _move_to_contacted(repo, rid)
        handler = DeferRegistrationHandler(repo, uow, event_publisher)
        result = handler.handle(DeferRegistrationCommand(request_id=rid, reason="Need docs"))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.DEFERRED

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = DeferRegistrationHandler(repo, uow, event_publisher)
        result = handler.handle(DeferRegistrationCommand(request_id="missing", reason="No"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


class TestDeclineRegistrationHandler:
    def test_declines(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        _move_to_contacted(repo, rid)
        handler = DeclineRegistrationHandler(repo, uow, event_publisher)
        result = handler.handle(DeclineRegistrationCommand(request_id=rid, reason="Not interested"))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.DECLINED

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = DeclineRegistrationHandler(repo, uow, event_publisher)
        result = handler.handle(DeclineRegistrationCommand(request_id="missing", reason="No"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


class TestCancelAdmissionRequestHandler:
    def test_cancels(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        handler = CancelAdmissionRequestHandler(repo, uow, event_publisher)
        result = handler.handle(CancelAdmissionRequestCommand(request_id=rid, reason="Withdrawn"))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.CANCELLED

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = CancelAdmissionRequestHandler(repo, uow, event_publisher)
        result = handler.handle(CancelAdmissionRequestCommand(request_id="missing", reason="No"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


class TestRequeueAdmissionRequestHandler:
    def test_requeues(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        _move_to_contacted(repo, rid)
        handler = RequeueAdmissionRequestHandler(repo, uow, event_publisher)
        result = handler.handle(RequeueAdmissionRequestCommand(request_id=rid))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.WAITING

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = RequeueAdmissionRequestHandler(repo, uow, event_publisher)
        result = handler.handle(RequeueAdmissionRequestCommand(request_id="missing"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


class TestRescheduleContactHandler:
    def test_reschedules(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        req = _get(repo, rid)
        req.queue()
        req.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
        handler = RescheduleContactHandler(repo, uow, event_publisher)
        result = handler.handle(RescheduleContactCommand(request_id=rid))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.WAITING

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = RescheduleContactHandler(repo, uow, event_publisher)
        result = handler.handle(RescheduleContactCommand(request_id="missing"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


class TestRequestEnrollmentHandler:
    def test_requests_enrollment(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        _move_to_contacted(repo, rid)
        req = _get(repo, rid)
        req.confirm(confirmed_by="Agent")
        handler = RequestEnrollmentHandler(repo, uow, event_publisher)
        result = handler.handle(RequestEnrollmentCommand(request_id=rid, enrolled_by="Admin"))
        assert result.is_success
        assert result.unwrap().status == AdmissionStatus.ENROLLED

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = RequestEnrollmentHandler(repo, uow, event_publisher)
        result = handler.handle(RequestEnrollmentCommand(request_id="missing", enrolled_by="Admin"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"

    def test_rejects_from_new(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        handler = RequestEnrollmentHandler(repo, uow, event_publisher)
        result = handler.handle(RequestEnrollmentCommand(request_id=rid, enrolled_by="Admin"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "INVALID_STATE"


class TestAddAdmissionNoteHandler:
    def test_adds_note(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        rid = _create_request(repo)
        handler = AddAdmissionNoteHandler(repo, uow, event_publisher)
        result = handler.handle(AddAdmissionNoteCommand(request_id=rid, content="Test note", created_by="Agent"))
        assert result.is_success
        assert len(result.unwrap().notes) == 1
        assert result.unwrap().notes[0].content == "Test note"
        uow.commit.assert_called_once()

    def test_not_found(self, repo: InMemoryAdmissionRepository, uow: Mock, event_publisher: Mock) -> None:
        handler = AddAdmissionNoteHandler(repo, uow, event_publisher)
        result = handler.handle(AddAdmissionNoteCommand(request_id="missing", content="Note", created_by="Agent"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


# ---------------------------------------------------------------------------
# Query Handlers
# ---------------------------------------------------------------------------


class TestGetAdmissionRequestByIdHandler:
    def test_returns_request(self, repo: InMemoryAdmissionRepository) -> None:
        rid = _create_request(repo)
        handler = GetAdmissionRequestByIdHandler(repo)
        result = handler.handle(GetAdmissionRequestByIdQuery(request_id=rid))
        assert result.is_success
        dto = result.unwrap()
        assert dto is not None
        assert dto.person_first_name == "John"

    def test_returns_failure_when_not_found(self, repo: InMemoryAdmissionRepository) -> None:
        handler = GetAdmissionRequestByIdHandler(repo)
        result = handler.handle(GetAdmissionRequestByIdQuery(request_id="missing"))
        assert result.is_failure
        err = result.error_or_none()
        assert err is not None
        assert err.code == "NOT_FOUND"


class TestListAdmissionRequestsHandler:
    def test_returns_all(self, repo: InMemoryAdmissionRepository) -> None:
        _create_request(repo, "req-1")
        _create_request(repo, "req-2")
        handler = ListAdmissionRequestsHandler(repo)
        result = handler.handle(ListAdmissionRequestsQuery())
        assert result.is_success
        assert len(result.unwrap()) == 2

    def test_returns_empty(self, repo: InMemoryAdmissionRepository) -> None:
        handler = ListAdmissionRequestsHandler(repo)
        result = handler.handle(ListAdmissionRequestsQuery())
        assert result.is_success
        assert result.unwrap() == []


class TestListAdmissionRequestsByStatusHandler:
    def test_returns_filtered(self, repo: InMemoryAdmissionRepository) -> None:
        rid1 = _create_request(repo, "req-1")
        _create_request(repo, "req-2")
        _get(repo, rid1).queue()
        handler = ListAdmissionRequestsByStatusHandler(repo)
        result = handler.handle(ListAdmissionRequestsByStatusQuery(status=AdmissionStatus.WAITING))
        assert result.is_success
        assert len(result.unwrap()) == 1

    def test_returns_empty_when_none(self, repo: InMemoryAdmissionRepository) -> None:
        _create_request(repo)
        handler = ListAdmissionRequestsByStatusHandler(repo)
        result = handler.handle(ListAdmissionRequestsByStatusQuery(status=AdmissionStatus.CONTACTED))
        assert result.is_success
        assert result.unwrap() == []


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _move_to_contacted(repo: InMemoryAdmissionRepository, rid: str) -> None:
    req = repo.get_by_id(rid)
    if req is None:
        return
    req.queue()
    req.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
    req.record_contact(result="Reached", contacted_by="Agent")
