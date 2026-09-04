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

from datetime import date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.admission.commands import (
    AddAdmissionNoteCommand,
    CancelAdmissionRequestCommand,
    ConfirmAdmissionRequestCommand,
    CreateAdmissionRequestCommand,
    DeclineAdmissionRequestCommand,
    DeferAdmissionRequestCommand,
    QueueForFollowUpCommand,
    RecordContactCommand,
    RecordManagementDecisionCommand,
    RequestEnrollmentCommand,
    ScheduleContactCommand,
)
from app.application.admission.handlers import (
    AddAdmissionNoteHandler,
    CancelAdmissionRequestHandler,
    ConfirmAdmissionRequestHandler,
    CreateAdmissionRequestHandler,
    DeclineAdmissionRequestHandler,
    DeferAdmissionRequestHandler,
    GetAdmissionRequestByIdHandler,
    ListAdmissionContactAttemptsHandler,
    ListAdmissionFollowUpsHandler,
    ListAdmissionManagementDecisionsHandler,
    ListAdmissionRequestsHandler,
    ListAdmissionStatusHistoryHandler,
    QueueForFollowUpHandler,
    RecordContactHandler,
    RecordManagementDecisionHandler,
    RequestEnrollmentHandler,
    ScheduleContactHandler,
    _AdmissionReferenceValidator,
)
from app.application.admission.queries import (
    GetAdmissionRequestByIdQuery,
    ListAdmissionContactAttemptsQuery,
    ListAdmissionFollowUpsQuery,
    ListAdmissionManagementDecisionsQuery,
    ListAdmissionRequestsQuery,
    ListAdmissionStatusHistoryQuery,
)
from app.db.base import Base
from app.domains.admission.events import (
    AdmissionContactRecorded,
    AdmissionContactScheduled,
    AdmissionManagementDecisionRecorded,
    AdmissionRequestCancelled,
    AdmissionRequestCreated,
    AdmissionRequestStatusChanged,
    EnrollmentRequested,
)
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.admission.value_objects import (
    AdmissionManagementDecisionValue,
    AdmissionStatus,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.admission.admission_contact_attempt_repository import (  # noqa: E501
    SqlAlchemyAdmissionContactAttemptRepository,
)
from app.infrastructure.persistence.admission.admission_management_decision_repository import (  # noqa: E501
    SqlAlchemyAdmissionManagementDecisionRepository,
)
from app.infrastructure.persistence.admission.admission_note_repository import (
    SqlAlchemyAdmissionNoteRepository,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)
from app.infrastructure.persistence.admission.admission_request_status_history_repository import (  # noqa: E501
    SqlAlchemyAdmissionRequestStatusHistoryRepository,
)
from app.infrastructure.persistence.admission.placement_result_repository import (
    SqlAlchemyPlacementResultRepository,
)
from app.infrastructure.persistence.admission.placement_test_repository import (
    SqlAlchemyPlacementTestRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.models.student import Student, StudentStatus
from app.models.subject import Subject
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository

TENANT = "tenant-a"
OTHER = "tenant-b"


@pytest.fixture

def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    # Greenfield core tables are NOT registered on Base.metadata (no
    # legacy ORM model exists for Admission — ADR-033 §11) — create them
    # explicitly, mirroring the migration DDL.
    from app.infrastructure.persistence.admission.admission_contact_attempts_table import (  # noqa: E501
        admission_contact_attempts_table,
    )
    from app.infrastructure.persistence.admission.admission_management_decisions_table import (  # noqa: E501
        admission_management_decisions_table,
    )
    from app.infrastructure.persistence.admission.admission_notes_table import (
        admission_notes_table,
    )
    from app.infrastructure.persistence.admission.admission_request_status_history_table import (  # noqa: E501
        admission_request_status_history_table,
    )
    from app.infrastructure.persistence.admission.admission_requests_table import (
        admission_requests_table,
    )
    from app.infrastructure.persistence.admission.admission_placement_level_overrides_table import (  # noqa: E501
        admission_placement_level_overrides_table,
    )
    from app.infrastructure.persistence.admission.admission_placement_results_table import (  # noqa: E501
        admission_placement_results_table,
    )
    from app.infrastructure.persistence.admission.admission_placement_tests_table import (  # noqa: E501
        admission_placement_tests_table,
    )

    admission_requests_table.create(engine)
    admission_notes_table.create(engine)
    # ACT-17 (ADR-033 §19.5) — the append-only transition log.
    admission_request_status_history_table.create(engine)
    # ACT-18 (ADR-033 §19.5) — the append-only BR-105/109 attempt log.
    admission_contact_attempts_table.create(engine)
    # ACT-21 (ADR-033 §19.5) — the append-only management-decision record.
    admission_management_decisions_table.create(engine)
    # ACT-24 (ADR-033 §20.6 items 2-4) — placement test, its single result,
    # and the append-only override trail beside the recommendation.
    admission_placement_tests_table.create(engine)
    admission_placement_results_table.create(engine)
    admission_placement_level_overrides_table.create(engine)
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


def _seed_subject(session, subject_id="subj-1", tenant=TENANT,
                  name="English", code="Eng") -> None:
    """Registration UX-01 D1 — same-tenant Subject reference."""
    s = Session(session.get_bind())
    try:
        s.add(
            Subject(
                id=subject_id, school_id=tenant, code=code,
                name=name, tenant_id=tenant, token="EN",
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
    subject_id="subj-1",
) -> None:
    s = Session(session.get_bind())
    try:
        s.add(
            Enrollment(
                id=enrollment_id, school_id=tenant, tenant_id=tenant, version=1,
                level_code="L1", level_name="Level One",
                student_id=student_id, subject_id=subject_id,
                program_id=program_id, level_id=level_id,
                status=EnrollmentStatus.ACTIVE,
            )
        )
        s.commit()
    finally:
        s.close()


def _repo(session, tenant=TENANT):
    return SqlAlchemyAdmissionRequestRepository(session, tenant_id=tenant)


def _history(session, tenant=TENANT):
    """ACT-17 (ADR-033 §19.5) — the append-only transition log repository.
    Every transition handler takes one: a committed status can never exist
    without its history row."""
    return SqlAlchemyAdmissionRequestStatusHistoryRepository(
        session, tenant_id=tenant
    )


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
        ProgramRepository(session), LevelRepository(session), CurriculumRepository(session), StudentRepository(session), SubjectRepository(session)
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


def _confirm(session, publisher, request_id, tenant=TENANT):
    """ADR-033 §19.4 narrows ``RequestEnrollment`` to CONFIRMED -> ENROLLED,
    so every enrollment-intake test confirms first (the owner's chain places
    confirmation before the enrollment request — OD-1 items 6/7)."""
    result = _transition(
        session, publisher, ConfirmAdmissionRequestHandler,
        ConfirmAdmissionRequestCommand(tenant_id=tenant, request_id=request_id),
        tenant,
    )
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


def _transition(session, publisher, handler_cls, command, tenant=TENANT):
    """Run one ACT-17 transition handler; returns the raw Result so both the
    legal and the rejected edges of §19.4 can be asserted.

    ``Confirm`` alone takes three further dependencies, because ACT-25 (§20.7)
    hangs the placement precondition on that command and on no other: the
    Program-side reader that answers whether the gate fires, and the two
    placement **readers** that answer whether it is satisfied. The programs
    ``_seed_refs`` creates leave ``requires_placement_test`` at its ACT-23
    default of false, so the gate fires nowhere in this module; its own
    evidence lives in ``test_admission_placement_gate_application.py``."""
    args = [
        _repo(session, tenant),
        SessionUnitOfWork(session),
        publisher,
        _history(session, tenant),
    ]
    if handler_cls is ConfirmAdmissionRequestHandler:
        args += [
            ProgramRepository(session),
            SqlAlchemyPlacementTestRepository(session, tenant_id=tenant),
            SqlAlchemyPlacementResultRepository(session, tenant_id=tenant),
        ]
    return handler_cls(*args).handle(command)


def _queue(session, publisher, request_id, tenant=TENANT):
    result = _transition(
        session, publisher, QueueForFollowUpHandler,
        QueueForFollowUpCommand(tenant_id=tenant, request_id=request_id),
        tenant,
    )
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


def _defer(session, publisher, request_id, tenant=TENANT):
    result = _transition(
        session, publisher, DeferAdmissionRequestHandler,
        DeferAdmissionRequestCommand(tenant_id=tenant, request_id=request_id),
        tenant,
    )
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


FOLLOW_UP = date(2026, 9, 1)


def _attempts(session, tenant=TENANT):
    """ACT-18 (ADR-033 §19.5) — the append-only BR-105/109 attempt log
    repository. It exposes ``add`` and reads only: no ``update``, no
    ``remove``."""
    return SqlAlchemyAdmissionContactAttemptRepository(session, tenant_id=tenant)


def _contact(session, publisher, handler_cls, command, tenant=TENANT):
    """Run one ACT-18 contact handler; returns the raw Result so both the
    legal and the rejected edges of §19.4 can be asserted."""
    return handler_cls(
        _repo(session, tenant),
        _attempts(session, tenant),
        SessionUnitOfWork(session),
        publisher,
        _history(session, tenant),
    ).handle(command)


def _schedule_contact(session, publisher, request_id, tenant=TENANT, **kw):
    result = _contact(
        session, publisher, ScheduleContactHandler,
        ScheduleContactCommand(
            tenant_id=tenant,
            request_id=request_id,
            next_follow_up_date=kw.pop("next_follow_up_date", FOLLOW_UP),
            **kw,
        ),
        tenant,
    )
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


def _record_contact(session, publisher, request_id, tenant=TENANT, **kw):
    result = _contact(
        session, publisher, RecordContactHandler,
        RecordContactCommand(
            tenant_id=tenant,
            request_id=request_id,
            result=kw.pop("result", "no answer"),
            **kw,
        ),
        tenant,
    )
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


D = AdmissionManagementDecisionValue


def _decisions(session, tenant=TENANT):
    """ACT-21 (ADR-033 §19.5) — the append-only management-decision record
    repository. It exposes ``add`` and reads only: no ``update``, no
    ``remove``, and no cross-request aggregate (§19.8)."""
    return SqlAlchemyAdmissionManagementDecisionRepository(session, tenant_id=tenant)


def _decide(session, publisher, request_id, tenant=TENANT, **kw):
    """Run ``RecordManagementDecisionHandler``; returns the raw Result so both
    the recorded and the refused cases can be asserted.

    Note the constructor argument list: request repository, decision
    repository, UoW, publisher — and **no history repository**. §19.3 gives the
    decision no lifecycle state, so there is no transition to log."""
    decision = kw.pop("decision", D.OPEN_GROUP)
    return RecordManagementDecisionHandler(
        _repo(session, tenant),
        _decisions(session, tenant),
        SessionUnitOfWork(session),
        publisher,
    ).handle(
        RecordManagementDecisionCommand(
            tenant_id=tenant,
            request_id=request_id,
            decision=getattr(decision, "value", decision),
            **kw,
        )
    )


def _decide_ok(session, publisher, request_id, tenant=TENANT, **kw):
    result = _decide(session, publisher, request_id, tenant, **kw)
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


def _cancel_for_count(session, publisher, request_id, tenant=TENANT):
    """Drive a request to CANCELLED so the pending-demand count can be observed
    excluding a terminal state."""
    result = CancelAdmissionRequestHandler(
        _repo(session, tenant),
        SessionUnitOfWork(session),
        publisher,
        _history(session, tenant),
    ).handle(
        CancelAdmissionRequestCommand(tenant_id=tenant, request_id=request_id)
    )
    assert not result.is_failure, result.error_or_none()
    return result.unwrap()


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
            ProgramRepository(session), LevelRepository(session), CurriculumRepository(session), StudentRepository(session), SubjectRepository(session)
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
                StudentRepository(session), SubjectRepository(session),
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
                StudentRepository(session), SubjectRepository(session),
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
                StudentRepository(session), SubjectRepository(session),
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
                StudentRepository(session), SubjectRepository(session),
            ),
        ).handle(_create_cmd(student_id="stu-1"))
        assert not result.is_failure, result.error_or_none()
        assert result.unwrap().student_id == "stu-1"

    def test_subject_id_is_stored_when_present(self, session, publisher) -> None:
        # Registration UX-01 D1 — the Admission request stores the Subject
        # selected during registration.
        _seed_refs(session)
        _seed_subject(session)
        repo = _repo(session)
        result = CreateAdmissionRequestHandler(
            repo, SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session), SubjectRepository(session),
            ),
        ).handle(_create_cmd(subject_id="subj-1"))
        assert not result.is_failure, result.error_or_none()
        assert result.unwrap().subject_id == "subj-1"

    def test_subject_same_tenant_parity_404(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_subject(session, tenant=OTHER)  # subject exists, foreign tenant
        result = CreateAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session), SubjectRepository(session),
            ),
        ).handle(_create_cmd(subject_id="subj-1"))
        _assert_failure(result, "NOT_FOUND")

    def test_blank_first_name_400(self, session, publisher) -> None:
        _seed_refs(session)
        result = CreateAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session), SubjectRepository(session),
            ),
        ).handle(_create_cmd(first_name=" "))
        _assert_failure(result, "VALIDATION")


class TestCancelAdmissionRequest:
    def test_cancels_and_publishes(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        cancelled_events = _capture(publisher, AdmissionRequestCancelled)
        result = CancelAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _history(session),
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
            _repo(session), SessionUnitOfWork(session), publisher,
            _history(session),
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
            _repo(session, tenant=OTHER), SessionUnitOfWork(session), publisher,
            _history(session, tenant=OTHER),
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
        result = CancelAdmissionRequestHandler(
            repo, uow, p2, _history(session)
        ).handle(
            CancelAdmissionRequestCommand(tenant_id=TENANT, request_id=dto.id)
        )
        assert not result.is_failure
        # second cancel on the terminal request — CANCELLED has no outbound
        # edge in the exhaustive §19.4 matrix, so this is a state CONFLICT
        # (409), not malformed input (§5.4 invariant 4).
        result = CancelAdmissionRequestHandler(
            repo, uow, publisher, _history(session)
        ).handle(
            CancelAdmissionRequestCommand(tenant_id=TENANT, request_id=dto.id)
        )
        _assert_failure(result, "CONFLICT")

    def test_cancel_is_accepted_from_every_non_terminal_state(
        self, session, publisher,
    ) -> None:
        """§19.4 widens ``CancelAdmissionRequest`` to every non-terminal
        state — WAITING, CONTACT_SCHEDULED, CONTACTED, DEFERRED and CONFIRMED
        all keep an outbound cancel edge."""
        _seed_refs(session)
        for prepare in (
            None,
            lambda rid: _queue(session, publisher, rid),
            lambda rid: _defer(session, publisher, rid),
            lambda rid: _confirm(session, publisher, rid),
        ):
            dto = _create_request(session, publisher)
            if prepare is not None:
                prepare(dto.id)
            result = CancelAdmissionRequestHandler(
                _repo(session), SessionUnitOfWork(session), publisher,
                _history(session),
            ).handle(
                CancelAdmissionRequestCommand(
                    tenant_id=TENANT, request_id=dto.id,
                )
            )
            assert not result.is_failure, result.error_or_none()
            assert result.unwrap().status is AdmissionStatus.CANCELLED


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
        _confirm(session, publisher, dto.id)  # §19.4: CONFIRMED -> ENROLLED
        enroll_events = _capture(publisher, EnrollmentRequested)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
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

    def test_unconfirmed_request_rejected(self, session, publisher) -> None:
        """§19.4 narrowing: NEW -> ENROLLED no longer exists as an edge, so a
        never-confirmed request is refused with CONFLICT (409) even when every
        enrollment probe would pass."""
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session)
        dto = _create_request(session, publisher)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
            )
        )
        _assert_failure(result, "CONFLICT")

    def test_missing_enrollment_404(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        dto = _create_request(session, publisher)
        _confirm(session, publisher, dto.id)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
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
        _confirm(session, publisher, dto.id)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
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
        _confirm(session, publisher, dto.id)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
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
        _confirm(session, publisher, dto.id)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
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
        _confirm(session, publisher, dto.id)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
            )
        )
        _assert_failure(result, "INVALID_STATE")

    def test_enrollment_subject_mismatch_422(self, session, publisher) -> None:
        # Registration UX-01 D1 consistency: the confirmed enrollment's
        # Subject must equal the admission request's Subject.
        _seed_refs(session)
        _seed_student(session)
        _seed_subject(session)  # subj-1 (request)
        _seed_subject(session, subject_id="subj-2", name="French", code="Fre")  # subj-2 (enrollment)
        _seed_enrollment(session, subject_id="subj-2")
        repo = _repo(session)
        result = CreateAdmissionRequestHandler(
            repo, SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session), SubjectRepository(session),
            ),
        ).handle(_create_cmd(subject_id="subj-1"))
        assert not result.is_failure, result.error_or_none()
        request_id = result.unwrap().id
        _confirm(session, publisher, request_id)
        confirmed = RequestEnrollmentHandler(
            repo, SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=request_id, enrollment_id="enr-1",
            )
        )
        _assert_failure(confirmed, "INVALID_STATE")

    def test_enrollment_subject_match_is_confirmed(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        _seed_subject(session)
        _seed_enrollment(session, subject_id="subj-1")
        repo = _repo(session)
        result = CreateAdmissionRequestHandler(
            repo, SessionUnitOfWork(session), publisher,
            _AdmissionReferenceValidator(
                ProgramRepository(session),
                LevelRepository(session),
                CurriculumRepository(session),
                StudentRepository(session), SubjectRepository(session),
            ),
        ).handle(_create_cmd(subject_id="subj-1"))
        assert not result.is_failure, result.error_or_none()
        request_id = result.unwrap().id
        _confirm(session, publisher, request_id)
        confirmed = RequestEnrollmentHandler(
            repo, SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=request_id, enrollment_id="enr-1",
            )
        )
        assert not confirmed.is_failure, confirmed.error_or_none()
        assert confirmed.unwrap().status is AdmissionStatus.ENROLLED
        assert confirmed.unwrap().subject_id == "subj-1"

    def test_already_enrolled_request_rejected(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session)
        dto = _create_request(session, publisher)
        _confirm(session, publisher, dto.id)
        handler = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
        )
        cmd = RequestEnrollmentCommand(
            tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
        )
        assert not handler.handle(cmd).is_failure
        result = handler.handle(cmd)  # ENROLLED is terminal -> 409
        _assert_failure(result, "CONFLICT")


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

class TestEnrollmentReference:
    """ACT-05 (E-4): forward traceability - the request records which
    enrollment it produced. Written ONLY by the confirmation intake;
    Admission still never writes enrollment persistence (E-1)."""

    def _enrollment_snapshot(self, session, enrollment_id="enr-1"):
        s = Session(session.get_bind())
        try:
            row = s.get(Enrollment, enrollment_id)
            return {c.name: getattr(row, c.name) for c in Enrollment.__table__.columns}
        finally:
            s.close()

    def test_intake_records_enrollment_reference(self, session, publisher) -> None:
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session)
        dto = _create_request(session, publisher)
        assert dto.enrollment_id is None  # open request carries no reference
        _confirm(session, publisher, dto.id)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
            )
        )
        assert not result.is_failure, result.error_or_none()
        assert result.unwrap().enrollment_id == "enr-1"
        # Persisted - survives a fresh read.
        fetched = GetAdmissionRequestByIdHandler(_repo(session)).handle(
            GetAdmissionRequestByIdQuery(tenant_id=TENANT, request_id=dto.id)
        )
        assert fetched.unwrap().enrollment_id == "enr-1"

    def test_cancelled_request_keeps_null_reference(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        result = CancelAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _history(session),
        ).handle(
            CancelAdmissionRequestCommand(tenant_id=TENANT, request_id=dto.id)
        )
        assert not result.is_failure
        assert result.unwrap().enrollment_id is None

    def test_intake_writes_nothing_to_enrollment_tables(self, session, publisher) -> None:
        """E-1 guard: the enrollment row is byte-identical after the intake
        - Admission records a reference, it never mutates the row."""
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session)
        dto = _create_request(session, publisher)
        _confirm(session, publisher, dto.id)
        before = self._enrollment_snapshot(session)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
            )
        )
        assert not result.is_failure, result.error_or_none()
        assert self._enrollment_snapshot(session) == before

    def test_confirm_writes_nothing_to_enrollment_tables(
        self, session, publisher,
    ) -> None:
        """E-1 guard for ACT-17: ``Confirm`` writes **no** enrollment row and
        creates **no** group (ADR-033 §19.4) — the enrollment table is
        untouched, and the request holds no reference yet."""
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session)
        dto = _create_request(session, publisher)
        before = self._enrollment_snapshot(session)
        confirmed = _confirm(session, publisher, dto.id)
        assert confirmed.status is AdmissionStatus.CONFIRMED
        assert confirmed.enrollment_id is None
        assert self._enrollment_snapshot(session) == before


class TestPipelineTransitionHandlers:
    """ACT-17 — the four transition handlers against the §19.4 matrix.

    Each handler is a thin ``_TransitionHandler`` subclass, so what is under
    test here is the shared contract: an illegal edge is CONFLICT (not
    VALIDATION), a foreign request is 404 with no existence leak, the domain
    event is published only after the commit succeeds, and every accepted
    transition appends exactly one history row."""

    def _decline(self, session, publisher, request_id, tenant=TENANT, reason=None):
        return _transition(
            session, publisher, DeclineAdmissionRequestHandler,
            DeclineAdmissionRequestCommand(
                tenant_id=tenant, request_id=request_id, reason=reason,
            ),
            tenant,
        )

    def test_queue_moves_new_to_waiting(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        queued = _queue(session, publisher, dto.id)
        assert queued.status is AdmissionStatus.WAITING
        # The persisted row agrees with the returned DTO.
        reloaded = _repo(session).get_by_id(AdmissionRequestId(dto.id))
        assert reloaded.status is AdmissionStatus.WAITING

    def test_defer_is_not_terminal(self, session, publisher) -> None:
        """OD-1 item 4: DEFERRED keeps the applicant in history and the
        request can be requeued. There is no auto-expiry and no overdue
        state — PR-7 has no parameters and stays NOT_DECIDED (§19.8)."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        deferred = _defer(session, publisher, dto.id)
        assert deferred.status is AdmissionStatus.DEFERRED
        requeued = _queue(session, publisher, dto.id)
        assert requeued.status is AdmissionStatus.WAITING

    def test_decline_is_terminal_with_no_reopen_edge(
        self, session, publisher,
    ) -> None:
        """OD-1 item 5: a returning declined applicant is a NEW request, so
        every edge out of DECLINED is refused."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        result = self._decline(session, publisher, dto.id, reason="no capacity")
        assert not result.is_failure, result.error_or_none()
        assert result.unwrap().status is AdmissionStatus.DECLINED
        for handler_cls, command_cls in (
            (QueueForFollowUpHandler, QueueForFollowUpCommand),
            (ConfirmAdmissionRequestHandler, ConfirmAdmissionRequestCommand),
            (DeferAdmissionRequestHandler, DeferAdmissionRequestCommand),
            (DeclineAdmissionRequestHandler, DeclineAdmissionRequestCommand),
        ):
            _assert_failure(
                _transition(
                    session, publisher, handler_cls,
                    command_cls(tenant_id=TENANT, request_id=dto.id),
                ),
                "CONFLICT",
            )

    def test_illegal_edge_is_conflict_not_validation(
        self, session, publisher,
    ) -> None:
        """ADR-033 §5.4 invariant 4 and §19.4 both state 409 for a rejected
        lifecycle edge; a malformed *configuration* is the 400 case. DEFERRED
        -> CONFIRMED is absent from the matrix."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _defer(session, publisher, dto.id)
        _assert_failure(
            _transition(
                session, publisher, ConfirmAdmissionRequestHandler,
                ConfirmAdmissionRequestCommand(
                    tenant_id=TENANT, request_id=dto.id,
                ),
            ),
            "CONFLICT",
        )

    def test_rejected_edge_persists_nothing(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _defer(session, publisher, dto.id)
        history_before = _history(session).list_by_request(TENANT, dto.id)
        _transition(
            session, publisher, ConfirmAdmissionRequestHandler,
            ConfirmAdmissionRequestCommand(tenant_id=TENANT, request_id=dto.id),
        )
        reloaded = _repo(session).get_by_id(AdmissionRequestId(dto.id))
        assert reloaded.status is AdmissionStatus.DEFERRED
        assert len(_history(session).list_by_request(TENANT, dto.id)) == len(
            history_before
        )

    def test_missing_request_404(self, session, publisher) -> None:
        _assert_failure(
            _transition(
                session, publisher, DeferAdmissionRequestHandler,
                DeferAdmissionRequestCommand(
                    tenant_id=TENANT, request_id="ghost",
                ),
            ),
            "NOT_FOUND",
        )

    def test_foreign_tenant_request_404(self, session, publisher) -> None:
        # ID-008A: a mutating command on a foreign entity is 404, never 403.
        _seed_refs(session)
        dto = _create_request(session, publisher)
        for handler_cls, command_cls in (
            (QueueForFollowUpHandler, QueueForFollowUpCommand),
            (ConfirmAdmissionRequestHandler, ConfirmAdmissionRequestCommand),
            (DeferAdmissionRequestHandler, DeferAdmissionRequestCommand),
            (DeclineAdmissionRequestHandler, DeclineAdmissionRequestCommand),
        ):
            _assert_failure(
                _transition(
                    session, publisher, handler_cls,
                    command_cls(tenant_id=OTHER, request_id=dto.id),
                    OTHER,
                ),
                "NOT_FOUND",
            )

    def test_each_transition_publishes_status_changed(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        events = _capture(publisher, AdmissionRequestStatusChanged)
        _queue(session, publisher, dto.id)
        assert len(events) == 1
        # The event carries the plain status tokens, not the value objects.
        assert events[0].from_status == AdmissionStatus.NEW.value
        assert events[0].to_status == AdmissionStatus.WAITING.value
        assert events[0].admission_id == dto.id
        assert events[0].tenant_id == TENANT

    def test_rejected_edge_publishes_nothing(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _defer(session, publisher, dto.id)
        events = _capture(publisher, AdmissionRequestStatusChanged)
        _transition(
            session, publisher, ConfirmAdmissionRequestHandler,
            ConfirmAdmissionRequestCommand(tenant_id=TENANT, request_id=dto.id),
        )
        assert events == []

    def test_reason_reaches_the_history_not_the_request(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        self._decline(session, publisher, dto.id, reason="no capacity")
        [entry] = _history(session).list_by_request(TENANT, dto.id)
        assert entry.reason == "no capacity"
        assert entry.from_status is AdmissionStatus.NEW
        assert entry.to_status is AdmissionStatus.DECLINED

    def test_overlong_reason_is_validation_not_conflict(
        self, session, publisher,
    ) -> None:
        """A bad *configuration* is 400 — the split half of the corrected
        ``_handle_domain_error`` mapping."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _assert_failure(
            self._decline(session, publisher, dto.id, reason="x" * 501),
            "VALIDATION",
        )
        reloaded = _repo(session).get_by_id(AdmissionRequestId(dto.id))
        assert reloaded.status is AdmissionStatus.NEW
        assert _history(session).list_by_request(TENANT, dto.id) == []


class TestListAdmissionStatusHistory:
    """ACT-17 — the log's only read surface (ADR-033 §19.5)."""

    def _list(self, session, request_id, tenant=TENANT):
        return ListAdmissionStatusHistoryHandler(
            _repo(session, tenant), _history(session, tenant),
        ).handle(
            ListAdmissionStatusHistoryQuery(
                tenant_id=tenant, request_id=request_id,
            )
        )

    def test_returns_the_chain_in_order(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _queue(session, publisher, dto.id)
        _defer(session, publisher, dto.id)
        _queue(session, publisher, dto.id)
        _confirm(session, publisher, dto.id)
        result = self._list(session, dto.id)
        assert not result.is_failure, result.error_or_none()
        entries = result.unwrap()
        assert [(e.from_status, e.to_status) for e in entries] == [
            (AdmissionStatus.NEW, AdmissionStatus.WAITING),
            (AdmissionStatus.WAITING, AdmissionStatus.DEFERRED),
            (AdmissionStatus.DEFERRED, AdmissionStatus.WAITING),
            (AdmissionStatus.WAITING, AdmissionStatus.CONFIRMED),
        ]
        assert all(e.tenant_id == TENANT for e in entries)
        assert all(e.admission_request_id == dto.id for e in entries)
        assert all(not hasattr(e, "version") for e in entries)

    def test_untouched_request_has_an_empty_log(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        assert self._list(session, dto.id).unwrap() == []

    def test_missing_request_404(self, session, publisher) -> None:
        _assert_failure(self._list(session, "ghost"), "NOT_FOUND")

    def test_foreign_tenant_request_404_parity(self, session, publisher) -> None:
        """404 parity in the handler; the API layer's ownership probe is what
        turns a cross-tenant *read* into 403 (ID-008A)."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _defer(session, publisher, dto.id)
        _assert_failure(self._list(session, dto.id, OTHER), "NOT_FOUND")

    def test_cancel_and_enroll_also_appear_in_the_log(
        self, session, publisher,
    ) -> None:
        """The log covers every lifecycle edge, including the two that shipped
        before ACT-17."""
        _seed_refs(session)
        _seed_student(session)
        _seed_enrollment(session)
        dto = _create_request(session, publisher)
        _confirm(session, publisher, dto.id)
        result = RequestEnrollmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            EnrollmentRepository(session), _history(session),
        ).handle(
            RequestEnrollmentCommand(
                tenant_id=TENANT, request_id=dto.id, enrollment_id="enr-1",
            )
        )
        assert not result.is_failure, result.error_or_none()
        entries = self._list(session, dto.id).unwrap()
        assert [e.to_status for e in entries] == [
            AdmissionStatus.CONFIRMED,
            AdmissionStatus.ENROLLED,
        ]

    def test_cancel_appends_a_row(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        result = CancelAdmissionRequestHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _history(session),
        ).handle(
            CancelAdmissionRequestCommand(tenant_id=TENANT, request_id=dto.id)
        )
        assert not result.is_failure, result.error_or_none()
        [entry] = self._list(session, dto.id).unwrap()
        assert entry.to_status is AdmissionStatus.CANCELLED
        assert entry.reason is None


class TestContactAttemptHandlers:
    """ACT-18 — ``ScheduleContact``/``RecordContact`` (ADR-033 §19.4/§19.5).

    Both own the BR-105/109 attempt row and return it; both append the
    status-history row in the SAME unit of work."""

    def test_schedule_appends_the_attempt_and_moves_the_request(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        attempt = _schedule_contact(
            session, publisher, dto.id, notes="parent asked for Tuesday",
            changed_by="user-1",
        )
        assert attempt.admission_request_id == dto.id
        assert attempt.tenant_id == TENANT
        assert attempt.next_follow_up_date == FOLLOW_UP
        assert attempt.result is None  # the contact has not happened yet
        assert attempt.attempted_by == "user-1"
        assert attempt.notes == "parent asked for Tuesday"
        request = _repo(session).get_by_id(AdmissionRequestId(dto.id))
        assert request.status is AdmissionStatus.CONTACT_SCHEDULED

    def test_record_appends_the_attempt_and_moves_the_request(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _queue(session, publisher, dto.id)
        attempt = _record_contact(
            session, publisher, dto.id, result="reached, wants a tour",
            next_follow_up_date=FOLLOW_UP, changed_by="user-2",
        )
        assert attempt.result == "reached, wants a tour"
        assert attempt.next_follow_up_date == FOLLOW_UP
        request = _repo(session).get_by_id(AdmissionRequestId(dto.id))
        assert request.status is AdmissionStatus.CONTACTED

    def test_the_attempt_and_the_history_row_land_together(
        self, session, publisher,
    ) -> None:
        """BR-105 plus OD-1 item 5: one unit of work, so a committed
        ``CONTACT_SCHEDULED`` can never exist without its attempt row."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _schedule_contact(session, publisher, dto.id)
        assert len(_attempts(session).list_by_request(TENANT, dto.id)) == 1
        entries = _history(session).list_by_request(TENANT, dto.id)
        assert [e.to_status for e in entries] == [
            AdmissionStatus.CONTACT_SCHEDULED
        ]

    def test_the_history_reason_is_not_the_attempt_result(
        self, session, publisher,
    ) -> None:
        """ACT-18 field 14 — result/notes belong to the attempt; copying
        either into the history reason would conflate the two records."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _queue(session, publisher, dto.id)
        _record_contact(session, publisher, dto.id, result="no answer",
                        notes="tried twice")
        [entry] = [
            e for e in _history(session).list_by_request(TENANT, dto.id)
            if e.to_status is AdmissionStatus.CONTACTED
        ]
        assert entry.reason is None

    def test_both_publish_their_ratified_event_post_commit(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        scheduled = _capture(publisher, AdmissionContactScheduled)
        recorded = _capture(publisher, AdmissionContactRecorded)
        changed = _capture(publisher, AdmissionRequestStatusChanged)
        _schedule_contact(session, publisher, dto.id)
        _record_contact(session, publisher, dto.id, result="spoke to guardian")
        assert len(scheduled) == 1
        assert scheduled[0].tenant_id == TENANT
        assert scheduled[0].admission_id == dto.id
        assert scheduled[0].next_follow_up_date == FOLLOW_UP
        assert len(recorded) == 1
        assert recorded[0].result == "spoke to guardian"
        assert len(changed) == 2

    def test_missing_request_404(self, session, publisher) -> None:
        _assert_failure(
            _contact(
                session, publisher, ScheduleContactHandler,
                ScheduleContactCommand(
                    tenant_id=TENANT, request_id="nope",
                    next_follow_up_date=FOLLOW_UP,
                ),
            ),
            "NOT_FOUND",
        )

    def test_foreign_tenant_request_404(self, session, publisher) -> None:
        """ID-008A parity: a mutating command aimed at another tenant's
        request is a 404, never a 403 and never data."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _assert_failure(
            _contact(
                session, publisher, RecordContactHandler,
                RecordContactCommand(
                    tenant_id=OTHER, request_id=dto.id, result="x",
                ),
                tenant=OTHER,
            ),
            "NOT_FOUND",
        )
        assert _attempts(session).list_by_request(TENANT, dto.id) == []

    def test_illegal_edge_is_conflict_and_persists_nothing(
        self, session, publisher,
    ) -> None:
        """§19.4 is exhaustive and has no self-edge: a second
        ``record-contact`` from CONTACTED is a CONFLICT, and nothing is
        appended — BR-109 is served by the authorized cycle instead."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _schedule_contact(session, publisher, dto.id)
        _record_contact(session, publisher, dto.id, result="first")
        result = _contact(
            session, publisher, RecordContactHandler,
            RecordContactCommand(
                tenant_id=TENANT, request_id=dto.id, result="second",
            ),
        )
        _assert_failure(result, "CONFLICT")
        assert len(_attempts(session).list_by_request(TENANT, dto.id)) == 2

    def test_br_109_multiple_contacts_via_the_authorized_cycle(
        self, session, publisher,
    ) -> None:
        """BR-109 — "a person may be contacted multiple times". Each pass
        through ``CONTACT_SCHEDULED`` -> ``CONTACTED`` appends its own rows;
        no row is ever edited."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _schedule_contact(session, publisher, dto.id)
        _record_contact(session, publisher, dto.id, result="no answer")
        _schedule_contact(session, publisher, dto.id,
                          next_follow_up_date=date(2026, 9, 8))
        _record_contact(session, publisher, dto.id, result="reached at last")
        rows = _attempts(session).list_by_request(TENANT, dto.id)
        assert len(rows) == 4
        assert [r.result for r in rows] == [
            None, "no answer", None, "reached at last",
        ]

    def test_overlong_result_is_validation_not_conflict(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _queue(session, publisher, dto.id)
        result = _contact(
            session, publisher, RecordContactHandler,
            RecordContactCommand(
                tenant_id=TENANT, request_id=dto.id, result="x" * 501,
            ),
        )
        _assert_failure(result, "VALIDATION")
        assert _attempts(session).list_by_request(TENANT, dto.id) == []

    def test_a_rejected_command_publishes_nothing(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        scheduled = _capture(publisher, AdmissionContactScheduled)
        _schedule_contact(session, publisher, dto.id)
        result = _contact(
            session, publisher, ScheduleContactHandler,
            ScheduleContactCommand(
                tenant_id=TENANT, request_id=dto.id,
                next_follow_up_date=FOLLOW_UP,
            ),
        )
        _assert_failure(result, "CONFLICT")
        assert len(scheduled) == 1

    def test_an_attempt_writes_no_admission_note(
        self, session, publisher,
    ) -> None:
        """ACT-18 field 14 — an attempt is not a note and does not absorb
        one: the notes table stays empty."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _schedule_contact(session, publisher, dto.id, notes="on the attempt")
        notes = SqlAlchemyAdmissionNoteRepository(
            session, tenant_id=TENANT
        ).list_by_request(TENANT, dto.id)
        assert notes == []


class TestListAdmissionContactAttempts:
    """ACT-18 — ``GET .../contact-attempts`` (ADR-033 §19.5). The only read
    surface the append-only attempt log has."""

    def _list(self, session, request_id, tenant=TENANT):
        return ListAdmissionContactAttemptsHandler(
            _repo(session, tenant), _attempts(session, tenant)
        ).handle(
            ListAdmissionContactAttemptsQuery(
                tenant_id=tenant, request_id=request_id
            )
        )

    def test_returns_the_history_in_order(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _schedule_contact(session, publisher, dto.id)
        _record_contact(session, publisher, dto.id, result="no answer")
        rows = self._list(session, dto.id).unwrap()
        assert [r.result for r in rows] == [None, "no answer"]
        assert all(r.tenant_id == TENANT for r in rows)
        assert all(r.admission_request_id == dto.id for r in rows)

    def test_untouched_request_has_an_empty_log(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        assert self._list(session, dto.id).unwrap() == []

    def test_missing_request_404(self, session, publisher) -> None:
        _assert_failure(self._list(session, "nope"), "NOT_FOUND")

    def test_foreign_tenant_request_404_parity(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _assert_failure(self._list(session, dto.id, tenant=OTHER), "NOT_FOUND")

    def test_tenant_isolation_on_the_log_itself(
        self, session, publisher,
    ) -> None:
        """The log itself is tenant-filtered: another tenant asking for the
        same request id gets nothing, not another school's attempts."""
        _seed_refs(session)
        mine = _create_request(session, publisher)
        _schedule_contact(session, publisher, mine.id)
        assert len(self._list(session, mine.id).unwrap()) == 1
        assert _attempts(session, OTHER).list_by_request(OTHER, mine.id) == []

    def test_the_log_has_no_update_or_delete_surface(self) -> None:
        """§19.5 append-only: there is no handler to write, because the
        repository contract exposes neither. An attempt is never silently
        deleted (OD-1 item 5)."""
        import app.application.admission.handlers as handlers

        names = dir(handlers)
        assert not any(
            "ContactAttempt" in n and ("Update" in n or "Delete" in n)
            for n in names
        )
        assert not hasattr(SqlAlchemyAdmissionContactAttemptRepository, "update")
        assert not hasattr(SqlAlchemyAdmissionContactAttemptRepository, "remove")


class TestListAdmissionFollowUps:
    """ACT-19 — ``GET /admission-requests/follow-ups?due_on=...`` (ADR-033
    §19.5): "call these parents today" as one indexed query instead of a
    per-request aggregate over the append-only attempt history.

    Plan ACT-19 field 11 asks for a due-day query test, a request with no
    follow-up date, timezone-boundary tests "since 'today' is a business-day
    judgment", tenant isolation, and "a test that the projection matches the
    latest attempt, since A1 makes the attempt authoritative"."""

    def _list(self, session, due_on, tenant=TENANT):
        return ListAdmissionFollowUpsHandler(_repo(session, tenant)).handle(
            ListAdmissionFollowUpsQuery(tenant_id=tenant, due_on=due_on)
        )

    def test_returns_the_requests_due_that_day(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _schedule_contact(session, publisher, dto.id, next_follow_up_date=FOLLOW_UP)

        rows = self._list(session, FOLLOW_UP).unwrap()
        assert [r.id for r in rows] == [dto.id]
        assert rows[0].next_follow_up_date == FOLLOW_UP
        assert rows[0].status is AdmissionStatus.CONTACT_SCHEDULED
        # The DTO carries the applicant the receptionist needs to make the
        # call; nothing extra is invented on the way out.
        assert rows[0].first_name == "Ada"

    def test_a_request_with_no_follow_up_date_is_absent(
        self, session, publisher,
    ) -> None:
        """Field 12 — "a request with no follow-up date is absent rather than
        defaulted into the queue"."""
        _seed_refs(session)
        untouched = _create_request(session, publisher)
        due = _create_request(session, publisher)
        _schedule_contact(session, publisher, due.id, next_follow_up_date=FOLLOW_UP)

        ids = [r.id for r in self._list(session, FOLLOW_UP).unwrap()]
        assert ids == [due.id]
        assert untouched.id not in ids

    def test_the_day_before_and_after_are_empty(self, session, publisher) -> None:
        """The boundary test field 11 asks for: the queue answers one business
        day at a time. "Due or overdue" would be the forbidden overdue concept
        (§19.6), so yesterday's follow-up does not leak into today's list and
        tomorrow's does not arrive early."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _schedule_contact(session, publisher, dto.id, next_follow_up_date=FOLLOW_UP)

        assert self._list(session, date(2026, 8, 31)).unwrap() == []
        assert self._list(session, date(2026, 9, 2)).unwrap() == []
        assert len(self._list(session, FOLLOW_UP).unwrap()) == 1

    def test_the_server_never_picks_the_day_itself(self) -> None:
        """"Today" is a business-day judgment and no source ratifies a school
        timezone, so ``due_on`` is required and carries no default — the caller,
        which knows its own local date, states the day it means. A defaulted
        ``date.today()`` would invent a timezone the sources do not define."""
        with pytest.raises(TypeError):
            ListAdmissionFollowUpsQuery(tenant_id=TENANT)
        assert "due_on" in ListAdmissionFollowUpsQuery.__dataclass_fields__
        field = ListAdmissionFollowUpsQuery.__dataclass_fields__["due_on"]
        import dataclasses

        assert field.default is dataclasses.MISSING
        assert field.default_factory is dataclasses.MISSING

    def test_the_same_calendar_day_matches_regardless_of_wall_clock(
        self, session, publisher,
    ) -> None:
        """The projection is a ``date``, not a timestamp, so a request whose
        attempt was made late at night is on the same day's list as one made in
        the morning — there is no hidden hour that shifts it across midnight."""
        _seed_refs(session)
        morning = _create_request(session, publisher)
        evening = _create_request(session, publisher)
        _schedule_contact(
            session, publisher, morning.id, next_follow_up_date=FOLLOW_UP
        )
        _schedule_contact(
            session, publisher, evening.id, next_follow_up_date=FOLLOW_UP
        )
        rows = self._list(session, FOLLOW_UP).unwrap()
        assert {r.id for r in rows} == {morning.id, evening.id}
        assert all(isinstance(r.next_follow_up_date, date) for r in rows)

    def test_tenant_isolation(self, session, publisher) -> None:
        """P3 — one school's call list never contains another's. The foreign
        row is seeded through its own tenant-scoped repository (the reference
        ids are shared fixtures, so both tenants cannot seed them), which is
        exactly the cross-tenant shape the handler must not see through."""
        from app.domains.admission.entities.admission_request import AdmissionRequest
        from app.domains.admission.value_objects import Applicant

        _seed_refs(session)
        mine = _create_request(session, publisher)
        _schedule_contact(session, publisher, mine.id, next_follow_up_date=FOLLOW_UP)

        theirs = AdmissionRequest.create(
            tenant_id=OTHER,
            applicant=Applicant(first_name="Grace", last_name="Hopper"),
            program_id="prog-1",
            level_id="lvl-1",
        )
        theirs.schedule_contact(next_follow_up_date=FOLLOW_UP)
        _repo(session, OTHER).add(theirs)
        session.commit()

        assert [r.id for r in self._list(session, FOLLOW_UP).unwrap()] == [mine.id]
        assert [
            r.id for r in self._list(session, FOLLOW_UP, tenant=OTHER).unwrap()
        ] == [str(theirs.id)]

    def test_the_projection_matches_the_latest_attempt(
        self, session, publisher,
    ) -> None:
        """Field 11's explicit requirement, and §19.5's ruling that "the
        contact attempt is the source of truth". Across the BR-109 cycle the
        queue always agrees with the last row in the attempt log — including
        when the last row closes the follow-up and the request leaves the
        queue entirely."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        second = date(2026, 9, 8)

        def latest_attempt():
            rows = _attempts(session).list_by_request(TENANT, dto.id)
            return rows[-1]

        def projection():
            return (
                GetAdmissionRequestByIdHandler(_repo(session))
                .handle(
                    GetAdmissionRequestByIdQuery(
                        tenant_id=TENANT, request_id=dto.id
                    )
                )
                .unwrap()
                .next_follow_up_date
            )

        _schedule_contact(session, publisher, dto.id, next_follow_up_date=FOLLOW_UP)
        assert projection() == latest_attempt().next_follow_up_date == FOLLOW_UP
        assert [r.id for r in self._list(session, FOLLOW_UP).unwrap()] == [dto.id]

        # A correction is a NEW attempt (§19.6 — never an edit), and the queue
        # follows it: the request moves off the old day and onto the new one.
        _record_contact(
            session, publisher, dto.id, result="no answer", next_follow_up_date=second
        )
        assert projection() == latest_attempt().next_follow_up_date == second
        assert self._list(session, FOLLOW_UP).unwrap() == []
        assert [r.id for r in self._list(session, second).unwrap()] == [dto.id]

        # A concluding attempt leaves nothing open, so the request drops out.
        _schedule_contact(session, publisher, dto.id, next_follow_up_date=second)
        _record_contact(session, publisher, dto.id, result="reached at last")
        assert latest_attempt().next_follow_up_date is None
        assert projection() is None
        assert self._list(session, second).unwrap() == []

    def test_the_queue_invents_no_state(self, session, publisher) -> None:
        """Field 14 / §19.6 — no overdue bucket, no escalation, no reminder and
        no task. The read returns admission-request DTOs and nothing else; it
        adds no field that means any of those, and no handler exists to write
        the projection outside the two commands that own it."""
        import app.application.admission.handlers as handlers

        forbidden = ("Overdue", "Escalat", "Reminder", "Notification", "Task", "Defer")
        offenders = [
            n
            for n in dir(handlers)
            if "FollowUp" in n and any(t in n for t in forbidden)
        ]
        assert offenders == []
        # No command sets the date directly: only ScheduleContact/RecordContact
        # carry ``next_follow_up_date`` (§19.5 — "written only by" those two).
        import app.application.admission.commands as commands

        writers = {
            n
            for n in dir(commands)
            if n.endswith("Command")
            and "next_follow_up_date"
            in getattr(getattr(commands, n), "__dataclass_fields__", {})
        }
        assert writers == {"ScheduleContactCommand", "RecordContactCommand"}


class TestRecordManagementDecision:
    """ACT-21 — ``POST .../management-decisions`` (ADR-033 §19.5).

    The load-bearing property is negative: **recording a decision executes
    nothing**. Most of the tests below therefore assert what did NOT happen."""

    def test_a_decision_is_recorded_and_attributed(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)

        decision = _decide_ok(
            session,
            publisher,
            dto.id,
            decision=D.OPEN_MULTIPLE,
            rationale="two cohorts fit the timetable",
            decided_by="user-7",
        )

        assert decision.tenant_id == TENANT
        assert decision.admission_request_id == dto.id
        assert decision.decision is D.OPEN_MULTIPLE
        assert decision.rationale == "two cohorts fit the timetable"
        assert decision.decided_by == "user-7"
        assert decision.decided_at is not None
        # The DTO exposes no version: an append-only row has none (§11).
        assert not hasattr(decision, "version")

    def test_the_demand_context_is_the_servers_not_the_clients(
        self, session, publisher,
    ) -> None:
        """Plan ACT-21 field 13: ``program_id``/``level_id`` come from the
        request and ``pending_demand_count`` from a COUNT the server runs, so
        the snapshot is a fact rather than a claim. The command carries none of
        the three — a client cannot assert its own figure."""
        _seed_refs(session)
        dto = _create_request(session, publisher)

        fields = RecordManagementDecisionCommand.__dataclass_fields__
        for forbidden in ("program_id", "level_id", "pending_demand_count"):
            assert forbidden not in fields, forbidden

        decision = _decide_ok(session, publisher, dto.id)
        assert decision.program_id == "prog-1"
        assert decision.level_id == "lvl-1"
        assert decision.pending_demand_count == 1

    def test_the_count_counts_the_four_pre_decision_states(
        self, session, publisher,
    ) -> None:
        """The pool is NEW / WAITING / CONTACT_SCHEDULED / CONTACTED. CONFIRMED
        and DEFERRED are already-decided outcomes and the three terminal states
        are closed, so none of them is pending demand.

        It stays a **count**: no threshold is applied and no label is derived,
        which is what keeps ACT-20 unimplemented rather than half-built."""
        _seed_refs(session)
        subject = _create_request(session, publisher)          # NEW
        waiting = _create_request(session, publisher)
        _queue(session, publisher, waiting.id)                 # WAITING
        scheduled = _create_request(session, publisher)
        _schedule_contact(session, publisher, scheduled.id)    # CONTACT_SCHEDULED
        contacted = _create_request(session, publisher)
        _schedule_contact(session, publisher, contacted.id)
        _record_contact(session, publisher, contacted.id, result="reached")
        assert (
            GetAdmissionRequestByIdHandler(_repo(session))
            .handle(
                GetAdmissionRequestByIdQuery(
                    tenant_id=TENANT, request_id=contacted.id
                )
            )
            .unwrap()
            .status
            is AdmissionStatus.CONTACTED
        )

        assert _decide_ok(session, publisher, subject.id).pending_demand_count == 4

        # Deciding an outcome removes the request from the pending pool.
        confirmed = _create_request(session, publisher)
        assert _decide_ok(session, publisher, subject.id).pending_demand_count == 5
        _confirm(session, publisher, confirmed.id)
        assert _decide_ok(session, publisher, subject.id).pending_demand_count == 4

        cancelled = _create_request(session, publisher)
        _cancel_for_count(session, publisher, cancelled.id)
        assert _decide_ok(session, publisher, subject.id).pending_demand_count == 4

    def test_the_count_is_scoped_to_the_requests_own_program_and_level(
        self, session, publisher,
    ) -> None:
        """The demand context is one program/level pair. A request in a
        different pair is different demand and must not inflate the snapshot."""
        from app.domains.admission.entities.admission_request import AdmissionRequest
        from app.domains.admission.value_objects import Applicant

        _seed_refs(session)
        mine = _create_request(session, publisher)
        elsewhere = AdmissionRequest.create(
            tenant_id=TENANT,
            applicant=Applicant(first_name="Grace", last_name="Hopper"),
            program_id="prog-1",
            level_id="lvl-other",
        )
        _repo(session).add(elsewhere)
        session.commit()

        assert _decide_ok(session, publisher, mine.id).pending_demand_count == 1

    def test_the_count_is_tenant_scoped(self, session, publisher) -> None:
        """Another school's pending demand is invisible: the snapshot would
        otherwise leak a competitor's volume through an arithmetic side
        channel."""
        from app.domains.admission.entities.admission_request import AdmissionRequest
        from app.domains.admission.value_objects import Applicant

        _seed_refs(session)
        mine = _create_request(session, publisher)
        for _ in range(3):
            theirs = AdmissionRequest.create(
                tenant_id=OTHER,
                applicant=Applicant(first_name="Grace", last_name="Hopper"),
                program_id="prog-1",
                level_id="lvl-1",
            )
            _repo(session, OTHER).add(theirs)
        session.commit()

        assert _decide_ok(session, publisher, mine.id).pending_demand_count == 1

    def test_recording_creates_no_group_and_moves_no_status(
        self, session, publisher,
    ) -> None:
        """Plan ACT-21 field 11's first named case, plus §19.3. The request is
        byte-identical afterwards: same status, same version, no status-history
        row appended, and no enrollment written (E-1)."""
        _seed_refs(session)
        dto = _create_request(session, publisher)

        def reloaded():
            return (
                GetAdmissionRequestByIdHandler(_repo(session))
                .handle(
                    GetAdmissionRequestByIdQuery(
                        tenant_id=TENANT, request_id=dto.id
                    )
                )
                .unwrap()
            )

        def history():
            return (
                ListAdmissionStatusHistoryHandler(_repo(session), _history(session))
                .handle(
                    ListAdmissionStatusHistoryQuery(
                        tenant_id=TENANT, request_id=dto.id
                    )
                )
                .unwrap()
            )

        before = reloaded()
        history_before = history()

        for value in D:
            _decide_ok(session, publisher, dto.id, decision=value)

        after = reloaded()
        assert after.status is before.status is AdmissionStatus.NEW
        assert after.version == before.version
        assert after.enrollment_id is None
        assert after.student_id is None
        assert after.next_follow_up_date == before.next_follow_up_date
        assert len(history()) == len(history_before)

    def test_reject_does_not_decline_and_delay_does_not_defer(
        self, session, publisher,
    ) -> None:
        """The two values that share vocabulary with §19.4 edges. DECLINED and
        DEFERRED remain reachable only through their own commands."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _decide_ok(session, publisher, dto.id, decision=D.REJECT)
        _decide_ok(session, publisher, dto.id, decision=D.DELAY)

        status = (
            GetAdmissionRequestByIdHandler(_repo(session))
            .handle(
                GetAdmissionRequestByIdQuery(tenant_id=TENANT, request_id=dto.id)
            )
            .unwrap()
            .status
        )
        assert status is AdmissionStatus.NEW

    def test_the_event_is_published_alone_post_commit(
        self, session, publisher,
    ) -> None:
        """``AdmissionManagementDecisionRecorded`` and nothing else: §19.3 gives
        the decision no state, so there is no companion
        ``AdmissionRequestStatusChanged``. The event is constructed by the
        handler, not drained from the aggregate — the aggregate is untouched, so
        it has no event to pull."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        recorded = _capture(publisher, AdmissionManagementDecisionRecorded)
        status_changes = _capture(publisher, AdmissionRequestStatusChanged)

        decision = _decide_ok(
            session, publisher, dto.id, decision=D.MERGE, decided_by="user-3"
        )

        assert len(recorded) == 1
        assert status_changes == []
        event = recorded[0]
        assert event.aggregate_id == dto.id
        assert event.aggregate_type == "AdmissionRequest"
        assert event.admission_id == dto.id
        assert event.tenant_id == TENANT
        assert event.management_decision_id == decision.id
        assert event.decision == "merge"
        assert event.decided_by == "user-3"

    def test_the_decision_is_durable_across_the_unit_of_work(
        self, session, publisher,
    ) -> None:
        """The handler commits through its own UoW, so the row survives an
        expiry of the identity map — it is not a session-cached object."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        recorded = _decide_ok(
            session, publisher, dto.id, decision=D.SPLIT, rationale="two rooms"
        )
        session.expire_all()

        fetched = _decisions(session).get_by_id(recorded.id)
        assert fetched is not None
        assert fetched.decision is D.SPLIT
        assert fetched.rationale == "two rooms"

    def test_missing_request_404(self, session, publisher) -> None:
        _seed_refs(session)
        _assert_failure(_decide(session, publisher, "nope"), "NOT_FOUND")

    def test_foreign_tenant_request_404_parity(self, session, publisher) -> None:
        """ID-008A: a cross-tenant target is indistinguishable from a missing
        one at this layer; the 403/404 split is the router's probe."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _assert_failure(
            _decide(session, publisher, dto.id, tenant=OTHER), "NOT_FOUND"
        )
        assert _decisions(session).list_by_request(TENANT, dto.id) == []

    def test_an_unratified_decision_string_is_refused(
        self, session, publisher,
    ) -> None:
        """§19.5 ratifies six values. ``approve`` is not one of them, and neither
        is any ACT-20 recommendation label — the handler rejects the string
        before the entity is built, so nothing is appended."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        for bad in ("approve", "recommended", "urgent", "OPEN_GROUP", ""):
            _assert_failure(
                _decide(session, publisher, dto.id, decision=bad), "VALIDATION"
            )
        assert _decisions(session).list_by_request(TENANT, dto.id) == []

    def test_an_overlong_rationale_is_refused(self, session, publisher) -> None:
        """500 characters is the entity's bound; the guard is a domain invariant
        surfaced as ``VALIDATION``, not a database truncation."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        assert _decide_ok(
            session, publisher, dto.id, rationale="x" * 500
        ).rationale == "x" * 500
        _assert_failure(
            _decide(session, publisher, dto.id, rationale="x" * 501), "VALIDATION"
        )

    def test_the_rationale_is_optional(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        assert _decide_ok(session, publisher, dto.id).rationale is None

    def test_the_handler_takes_no_history_group_or_enrollment_repository(
        self,
    ) -> None:
        """A structural guard on the constructor. The decision executes nothing
        (§19.5), so the handler is given nothing to execute *with*: no status
        history (no transition), no group repository (§19.8/GOV-03 placement is
        not this act's), and no enrollment surface at all (E-1)."""
        import inspect

        params = list(
            inspect.signature(RecordManagementDecisionHandler.__init__).parameters
        )
        assert params == ["self", "repository", "decisions", "uow", "event_publisher"]
        blob = " ".join(params).lower()
        for forbidden in ("history", "group", "enrollment", "student", "notes"):
            assert forbidden not in blob

    def test_the_dto_exposes_no_version(self, session, publisher) -> None:
        """ADR-028 P4 plus the append-only leaf shape: the record has no
        ``version`` column to expose, and the request's own version is not
        rendered on the decision."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        recorded = _decide_ok(session, publisher, dto.id)
        assert not hasattr(recorded, "version")
        assert not hasattr(recorded, "group_id")
        assert not hasattr(recorded, "enrollment_id")

    def test_a_superseding_decision_appends_rather_than_edits(
        self, session, publisher,
    ) -> None:
        """§19.5 append-only: management changing its mind produces a second
        row, so the record of what was decided when stays complete."""
        _seed_refs(session)
        dto = _create_request(session, publisher)
        first = _decide_ok(session, publisher, dto.id, decision=D.DELAY)
        second = _decide_ok(session, publisher, dto.id, decision=D.OPEN_GROUP)

        assert first.id != second.id
        rows = _decisions(session).list_by_request(TENANT, dto.id)
        assert [r.decision for r in rows] == [D.DELAY, D.OPEN_GROUP]


class TestListAdmissionManagementDecisions:
    """ACT-21 — ``GET .../management-decisions`` (ADR-033 §19.5). The only read
    surface the record has: one request's own decisions, in order. There is no
    per-program or cross-request aggregate, because that is the shape of the
    recommendation table §19.8 declines to build."""

    def _list(self, session, request_id, tenant=TENANT):
        return ListAdmissionManagementDecisionsHandler(
            _repo(session, tenant), _decisions(session, tenant)
        ).handle(
            ListAdmissionManagementDecisionsQuery(
                tenant_id=tenant, request_id=request_id
            )
        )

    def test_returns_the_record_in_order(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _decide_ok(session, publisher, dto.id, decision=D.DELAY, rationale="wait")
        _decide_ok(session, publisher, dto.id, decision=D.OPEN_MULTIPLE)

        rows = self._list(session, dto.id).unwrap()
        assert [r.decision for r in rows] == [D.DELAY, D.OPEN_MULTIPLE]
        assert [r.rationale for r in rows] == ["wait", None]
        assert all(r.tenant_id == TENANT for r in rows)
        assert all(r.admission_request_id == dto.id for r in rows)
        assert all(r.pending_demand_count >= 1 for r in rows)

    def test_undecided_request_has_an_empty_record(
        self, session, publisher,
    ) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        assert self._list(session, dto.id).unwrap() == []

    def test_missing_request_404(self, session, publisher) -> None:
        _assert_failure(self._list(session, "nope"), "NOT_FOUND")

    def test_foreign_tenant_request_404_parity(self, session, publisher) -> None:
        _seed_refs(session)
        dto = _create_request(session, publisher)
        _decide_ok(session, publisher, dto.id)
        _assert_failure(self._list(session, dto.id, tenant=OTHER), "NOT_FOUND")

    def test_tenant_isolation_on_the_record_itself(
        self, session, publisher,
    ) -> None:
        """Another school asking for the same request id gets nothing, not this
        school's decisions."""
        _seed_refs(session)
        mine = _create_request(session, publisher)
        _decide_ok(session, publisher, mine.id)
        assert len(self._list(session, mine.id).unwrap()) == 1
        assert _decisions(session, OTHER).list_by_request(OTHER, mine.id) == []

    def test_the_record_has_no_update_or_delete_surface(self) -> None:
        """§19.5 append-only: no handler writes to an existing row, because the
        repository contract exposes neither ``update`` nor ``remove``."""
        import app.application.admission.handlers as handlers

        names = dir(handlers)
        assert not any(
            "ManagementDecision" in n and ("Update" in n or "Delete" in n)
            for n in names
        )
        assert not hasattr(
            SqlAlchemyAdmissionManagementDecisionRepository, "update"
        )
        assert not hasattr(
            SqlAlchemyAdmissionManagementDecisionRepository, "remove"
        )

    def test_there_is_no_cross_request_decision_aggregate(self) -> None:
        """§19.8 refuses the recommendation table; ACT-21 must not smuggle its
        shape in as a query. The read is per-request, full stop."""
        import app.application.admission.handlers as handlers
        import app.application.admission.queries as queries

        for module in (handlers, queries):
            for name in dir(module):
                lowered = name.lower()
                if "decision" not in lowered and "demand" not in lowered:
                    continue
                assert "recommend" not in lowered, name
                assert "byprogram" not in lowered, name
                assert "aggregate" not in lowered, name
        assert not hasattr(
            SqlAlchemyAdmissionManagementDecisionRepository,
            "list_by_program_level",
        )

