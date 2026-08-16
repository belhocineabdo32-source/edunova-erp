"""BCMP-006 (Admission BC) — application handler tests (ADR-033 §5.4/§7/§8).

Covers: CreateAdmissionRequest (program/level same-tenant parity -> 404,
level↔program pairing -> INVALID_STATE 422, student same-tenant parity ->
404, applicant validation -> VALIDATION 400, post-commit
AdmissionRequestCreated), CancelAdmissionRequest (missing/foreign -> 404,
terminal-state -> VALIDATION, post-commit AdmissionRequestCancelled),
AddAdmissionNote (missing -> 404, content bound -> VALIDATION, no event),
RequestEnrollment (the ADR-033 §8 intake matrix: missing enrollment 404,
foreign-tenant enrollment 404, student mismatch 422, program/level
mismatch 422, post-commit EnrollmentRequested), GetById/List
(tenant-scoped; foreign -> 404), and the tenant-isolation invariant across
every handler.
"""

from __future__ import annotations

from datetime import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.admission.commands import (
    AddAdmissionNoteCommand,
    CancelAdmissionRequestCommand,
    CreateAdmissionRequestCommand,
    RequestEnrollmentCommand,
)
from app.application.admission.handlers import (
    AddAdmissionNoteHandler,
    CancelAdmissionRequestHandler,
    CreateAdmissionRequestHandler,
    GetAdmissionRequestByIdHandler,
    ListAdmissionRequestsHandler,
    RequestEnrollmentHandler,
    _AdmissionReferenceValidator,
)
from app.application.admission.queries import (
    GetAdmissionRequestByIdQuery,
    ListAdmissionRequestsQuery,
)
from app.db.base import Base
from app.domains.admission.events import (
    AdmissionRequestCancelled,
    AdmissionRequestCreated,
    EnrollmentRequested,
)
from app.domains.admission.value_objects import AdmissionStatus
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.admission.admission_note_repository import (
    SqlAlchemyAdmissionNoteRepository,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.models.student import Student, StudentStatus
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository

TENANT = "tenant-a"
OTHER = "tenant-b"


@pytest.fixture

def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    # Greenfield core tables are NOT registered on Base.metadata (no
    # legacy ORM model exists for Admission — ADR-033 §11) — create them
    # explicitly, mirroring the migration DDL.
    from app.infrastructure.persistence.admission.admission_notes_table import (
        admission_notes_table,
    )
    from app.infrastructure.persistence.admission.admission_requests_table import (
        admission_requests_table,
    )

    admission_requests_table.create(engine)
    admission_notes_table.create(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


@pytest.fixture
def publisher():
    return InMemoryEventPublisher()


def _capture(publisher, event_cls):
    captured = []
    publisher.subscribe(event_cls, captured.append)
    return captured


def _seed_refs(session, tenant=TENANT) -> None:
    s = Session(session.get_bind())
    try:
        s.add_all(
            [
                Program(
                    id="prog-1", school_id=tenant, tenant_id=tenant, version=1,
                    code="P1", name="Prog",
                ),
                # ADR-044 Phase 1 (Q2): Level is Curriculum-scoped.
                Curriculum(
                    id="cur-1", school_id=tenant, tenant_id=tenant, version=1,
                    program_id="prog-1", code="CUR", name="Default",
                ),
                Level(
                    id="lvl-1", school_id=tenant, tenant_id=tenant, version=1,
                    curriculum_id="cur-1", code="L1", name="Level One",
                ),
            ]
        )
        s.commit()
    finally:
        s.close()


def _seed_student(session, student_id="stu-1", tenant=TENANT) -> None:
    s = Session(session.get_bind())
    try:
        s.add(
            Student(
                id=student_id, school_id=tenant, student_code="S-1",
                first_name="Ada", last_name="Lovelace",
                gender="female", enrollment_date=datetime(2026, 1, 1).date(),
                status=StudentStatus.ACTIVE,
            )
        )
        s.commit()
    finally:
        s.close()


def _seed_enrollment(
    session,
    enrollment_id="enr-1",
    tenant=TENANT,
    student_id="stu-1",
    program_id="prog-1",
    level_id="lvl-1",
) -> None:
    s = Session(session.get_bind())
    try:
        s.add(
            Enrollment(
                id=enrollment_id, school_id=tenant, tenant_id=tenant, version=1,
                level_code="L1", level_name="Level One",
                student_id=student_id, subject_id="subj-1",
                program_id=program_id, level_id=level_id,
                status=EnrollmentStatus.ACTIVE,
            )
        )
        s.commit()
    finally:
        s.close()


def _repo(session, tenant=TENANT):
    return SqlAlchemyAdmissionRequestRepository(session, tenant_id=tenant)


def _create_cmd(**kw):
    defaults = {
        "tenant_id": TENANT,
        "first_name": "Ada",
        "last_name": "Lovelace",
        "program_id": "prog-1",
        "level_id": "lvl-1",
    }
    defaults.update(kw)
    return CreateAdmissionRequestCommand(**defaults)


def _create_request(session, publisher, tenant=TENANT):
    """Happy-path helper — request with reference identity anchored."""
    repo = _repo(session, tenant)
    uow = SessionUnitOfWork(session)
    validator = _AdmissionReferenceValidator(
        ProgramRepository(session), LevelRepository(session), CurriculumRepository(session), StudentRepository(session)
    )
    result = CreateAdmissionRequestHandler(
        repo, uow, publisher, validator
    ).handle(_create_cmd(tenant_id=tenant))
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


def _assert_failure(result, code):
    assert result.is_failure
    failure = result.error_or_none()
    assert failure.code == code, failure


class TestCreateAdmissionRequest:
    def test_creates_new_request_and_publishes_created(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        captured = _capture(publisher, AdmissionRequestCreated)
        dto = _create_request(session, publisher)
        assert dto.status is AdmissionStatus.NEW
        assert dto.tenant_id == TENANT
        assert dto.program_id == "prog-1"
        assert dto.level_id == "lvl-1"
        assert dto.first_name == "Ada"
        assert dto.version == 1
        assert len(captured) == 1
        assert captured[0].admission_id == dto.id

    def test_program_same_tenant_parity_404(self, session, publisher) -> None:
        _seed_refs(session, tenant=OTHER)  # refs exist, but in another tenant
        repo = _repo(session)
        validator = _AdmissionReferenceValidator(
            ProgramRepository(session), LevelRepository(session), CurriculumRepository(session), StudentRepository(session)
        )
        result = CreateAdmissionRequestHandler(
            repo, SessionUnitOfWork(session), publisher, validator
        ).handle(_create_cmd())
        _assert_failure(result, "NOT_FOUND")

    def test_missing_program_404(self, session, publisher) -> None:
        result = CreateAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session),
            ),
        ).handle(_create_cmd())
        _assert_failure(result, "NOT_FOUND")

    def test_level_not_in_program_422(self, session, publisher) -> None:
        _seed_refs(session)
        s = Session(session.get_bind())
        try:
            s.add(
                Curriculum(
                    id="cur-2", school_id=TENANT, tenant_id=TENANT, version=1,
                    program_id="prog-other", code="CUR", name="Default",
                )
            )
            s.add(
                Level(
                    id="lvl-2", school_id=TENANT, tenant_id=TENANT, version=1,
                    curriculum_id="cur-2", code="L2", name="Level Two",
                )
            )
            s.commit()
        finally:
            s.close()
        result = CreateAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session),
            ),
        ).handle(_create_cmd(level_id="lvl-2"))
        _assert_failure(result, "INVALID_STATE")

    def test_student_same_tenant_parity_404(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session, tenant=OTHER)
        result = CreateAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session),
            ),
        ).handle(_create_cmd(student_id="stu-1"))
        _assert_failure(result, "NOT_FOUND")

    def test_student_id_is_captured_when_present(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        repo = _repo(session)
        result = CreateAdmissionRequestHandler(
            repo, SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session),
            ),
        ).handle(_create_cmd(student_id="stu-1"))
        assert not result.is_failure, result.error_or_none()
        assert result.unwrap().student_id == "stu-1"

    def test_blank_first_name_400(self, session, publisher) -> None:
        _seed_refs(session)
        result = CreateAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session),
            ),
        ).handle(_create_cmd(first_name=" "))
        _assert_failure(result, "VALIDATION")


class TestCancelAdmissionRequest:
    def test_cancels_and_publishes(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        cancelled_events = _capture(publisher, AdmissionRequestCancelled)
        result = CancelAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher
        ).handle(
            CancelAdmissionRequestCommand(
                tenant_id=TENANT, request_id=dto.id, cancelled_by="user-1",
            )
        )
        assert not result.is_failure, result.error_or_none()
        assert result.unwrap().status is AdmissionStatus.CANCELLED
        assert len(cancelled_events) == 1
        assert cancelled_events[0].admission_id == dto.id

    def test_missing_request_404(self, session, publisher) -> None:
        result = CancelAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher
        ).handle(
            CancelAdmissionRequestCommand(
                tenant_id=TENANT, request_id="nope",
            )
        )
        _assert_failure(result, "NOT_FOUND")

    def test_foreign_tenant_request_404(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher, tenant=TENANT)
        result = CancelAdmissionRequestHandler(
            _repo(session, tenant=OTHER), SessionUnitOfWork(session), publisher
        ).handle(
            CancelAdmissionRequestCommand(
                tenant_id=OTHER, request_id=dto.id,
            )
        )
        _assert_failure(result, "NOT_FOUND")

    def test_terminal_state_rejected(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        repo = _repo(session)
        uow = SessionUnitOfWork(session)
        p2 = InMemoryEventPublisher()
        result = CancelAdmissionRequestHandler(repo, uow, p2).handle(
            CancelAdmissionRequestCommand(tenant_id=TENANT, request_id=dto.id)
        )
        assert not result.is_failure
        # second cancel on the terminal request
        result = CancelAdmissionRequestHandler(
            repo, uow, publisher
        ).handle(
            CancelAdmissionRequestCommand(tenant_id=TENANT, request_id=dto.id)
        )
        _assert_failure(result, "VALIDATION")


class TestAddAdmissionNote:
    def test_adds_note_without_event(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        notes = SqlAlchemyAdmissionNoteRepository(session, tenant_id=TENANT)
        result = AddAdmissionNoteHandler(
            _repo(session), notes, SessionUnitOfWork(session)
        ).handle(
            AddAdmissionNoteCommand(
                tenant_id=TENANT, request_id=dto.id, content="Follow up",
                created_by="user-1",
            )
        )
        assert not result.is_failure, result.error_or_none()
        note = result.unwrap()
        assert note.admission_request_id == dto.id
        assert note.content == "Follow up"
        assert note.created_by == "user-1"
        # notes carry no event — the ratified catalog (ADR-033 §10) has
        # exactly 3 events and AddAdmissionNote emits none of them
        captured = []
        for cls in (
            AdmissionRequestCreated,
            AdmissionRequestCancelled,
            EnrollmentRequested,
        ):
            publisher.subscribe(cls, captured.append)
        result2 = AddAdmissionNoteHandler(
            _repo(session),
            SqlAlchemyAdmissionNoteRepository(session, tenant_id=TENANT),
            SessionUnitOfWork(session),
        ).handle(
            AddAdmissionNoteCommand(
                tenant_id=TENANT, request_id=dto.id, content="Second note",
            )
        )
        assert not result2.is_failure, result2.error_or_none()
        assert captured == []

    def test_missing_request_404(self, session, publisher) -> None:
        notes = SqlAlchemyAdmissionNoteRepository(session, tenant_id=TENANT)
        result = AddAdmissionNoteHandler(
            _repo(session), notes, SessionUnitOfWork(session)
        ).handle(
            AddAdmissionNoteCommand(
                tenant_id=TENANT, request_id="nope", content="x",
            )
        )
        _assert_failure(result, "NOT_FOUND")

    def test_oversized_content_400(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        notes = SqlAlchemyAdmissionNoteRepository(session, tenant_id=TENANT)
        result = AddAdmissionNoteHandler(
            _repo(session), notes, SessionUnitOfWork(session)
        ).handle(
            AddAdmissionNoteCommand(
                tenant_id=TENANT, request_id=dto.id, content="x" * 2001,
            )
        )
        _assert_failure(result, "VALIDATION")


class TestRequestEnrollment:
    def test_confirmed_intake_transitions_to_enrolled(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session)
        dto = _create_request(session, publisher)
        enroll_events = _capture(publisher, EnrollmentRequested)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
            )
        )
        assert not result.is_failure, result.error_or_none()
        enrolled = result.unwrap()
        assert enrolled.status is AdmissionStatus.ENROLLED
        assert enrolled.student_id == "stu-1"  # captured from the enrollment
        assert len(enroll_events) == 1
        event = enroll_events[0]
        assert event.admission_id == dto.id
        assert event.enrollment_id == "enr-1"
        assert event.student_id == "stu-1"

    def test_missing_enrollment_404(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        dto = _create_request(session, publisher)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="nope",
            )
        )
        _assert_failure(result, "NOT_FOUND")

    def test_foreign_tenant_enrollment_404(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session, tenant=OTHER)
        dto = _create_request(session, publisher)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
            )
        )
        _assert_failure(result, "NOT_FOUND")

    def test_student_mismatch_422(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session, student_id="stu-1")
        _seed_student(session, student_id="stu-2")
        _seed_enrollment(session, student_id="stu-2")
        dto = _create_request(session, publisher)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
                student_id="stu-1",
            )
        )
        _assert_failure(result, "INVALID_STATE")

    def test_program_mismatch_422(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session, program_id="prog-other")
        dto = _create_request(session, publisher)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
            )
        )
        _assert_failure(result, "INVALID_STATE")

    def test_level_mismatch_422(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session, level_id="lvl-other")
        dto = _create_request(session, publisher)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
            )
        )
        _assert_failure(result, "INVALID_STATE")

    def test_already_enrolled_request_rejected(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session)
        dto = _create_request(session, publisher)
        handler = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session),
        )
        cmd = RequestEnrollmentCommand(
            tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
        )
        assert not handler.handle(cmd).is_failure
        result = handler.handle(cmd)  # terminal state
        _assert_failure(result, "VALIDATION")


class TestQueries:
    def test_get_by_id_tenant_scoped(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        handler = GetAdmissionRequestByIdHandler(_repo(session))
        ok = handler.handle(
            GetAdmissionRequestByIdQuery(tenant_id=TENANT, request_id=dto.id)
        )
        assert not ok.is_failure
        assert ok.unwrap().id == dto.id
        foreign = handler.handle(
            GetAdmissionRequestByIdQuery(tenant_id=OTHER, request_id=dto.id)
        )
        _assert_failure(foreign, "NOT_FOUND")

    def test_list_is_tenant_scoped(self, session, publisher) -> None:
        _seed_refs(session)
        _create_request(session, publisher)  # TENANT
        other_repo = _repo(session, tenant=OTHER)
        # a request created under TENANT never appears in OTHER's list
        result = ListAdmissionRequestsHandler(other_repo).handle(
            ListAdmissionRequestsQuery(tenant_id=OTHER)
        )
        assert not result.is_failure
        assert result.unwrap() == []
        mine = ListAdmissionRequestsHandler(_repo(session)).handle(
            ListAdmissionRequestsQuery(tenant_id=TENANT)
        )
        assert not mine.is_failure
        assert len(mine.unwrap()) == 1