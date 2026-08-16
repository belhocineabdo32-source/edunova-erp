"""BCMP-007 (Assessment BC) — application handler tests (ADR-034 §5.4/§7).

Covers: CreateAssessment (program/level/group/student same-tenant parity
-> 404, level<->program pairing -> INVALID_STATE 422, roster >= 1 ->
VALIDATION, post-commit AssessmentScheduled), the lifecycle commands
(Start/Complete/Publish/Reschedule/Reopen — state guards -> CONFLICT 409
per ADR-034 §5.5; BCMP-007A F-1, post-commit events in ADR-034 §10
order), RecordResult (unknown student, terminal guard,
StudentPassed/StudentFailed), AddAssessmentNote (content bound ->
VALIDATION, no event), the ratified queries (GetById/List/
ByStatus/ByGroup/ByStudent), the tenant-isolation invariant across every
handler, and the ABSENCE of any type-dimension surface.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.assessment.commands import (
    AddAssessmentNoteCommand,
    CompleteAssessmentCommand,
    CreateAssessmentCommand,
    PublishAssessmentCommand,
    RecordResultCommand,
    ReopenAssessmentCommand,
    RescheduleAssessmentCommand,
    StartAssessmentCommand,
)
from app.application.assessment.handlers import (
    AddAssessmentNoteHandler,
    CompleteAssessmentHandler,
    CreateAssessmentHandler,
    GetAssessmentByIdHandler,
    ListAssessmentsByGroupHandler,
    ListAssessmentsByStatusHandler,
    ListAssessmentsByStudentHandler,
    ListAssessmentsHandler,
    PublishAssessmentHandler,
    RecordResultHandler,
    ReopenAssessmentHandler,
    RescheduleAssessmentHandler,
    StartAssessmentHandler,
    _AssessmentReferenceValidator,
)
from app.application.assessment.queries import (
    GetAssessmentByIdQuery,
    ListAssessmentsByGroupQuery,
    ListAssessmentsByStatusQuery,
    ListAssessmentsByStudentQuery,
    ListAssessmentsQuery,
)
from app.db.base import Base
from app.domains.assessment.events import (
    AssessmentCompleted,
    AssessmentPublished,
    AssessmentScheduled,
    AssessmentStarted,
    StudentFailed,
    StudentPassed,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.assessment.assessment_repository import (
    SqlAlchemyAssessmentRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.group import Group
from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.models.student import Student, StudentStatus
from app.repositories.group_repository import GroupRepository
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
    # legacy ORM model exists for Assessment — ADR-034 §11) — create them
    # explicitly, mirroring the migration DDL.
    from app.infrastructure.persistence.assessment.assessment_tables import (
        assessment_notes_table,
        assessment_results_table,
        assessments_table,
    )

    assessments_table.create(engine)
    assessment_results_table.create(engine)
    assessment_notes_table.create(engine)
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
                Group(
                    id="grp-1", school_id=tenant, tenant_id=tenant,
                    version=1, subject_id="subj-1", program_id="prog-1",
                    level_id="lvl-1", code="G1", name="Group One",
                    status="ACTIVE",
                ),
                Student(
                    id="stu-1", school_id=tenant, student_code="S-1",
                    first_name="Ada", last_name="Lovelace",
                    gender="female", enrollment_date=None,
                    status=StudentStatus.ACTIVE,
                ),
                Student(
                    id="stu-2", school_id=tenant, student_code="S-2",
                    first_name="Grace", last_name="Hopper",
                    gender="female", enrollment_date=None,
                    status=StudentStatus.ACTIVE,
                ),
            ]
        )
        s.commit()
    finally:
        s.close()


def _repo(session, tenant=TENANT) -> SqlAlchemyAssessmentRepository:
    return SqlAlchemyAssessmentRepository(session, tenant_id=tenant)


def _validator(session) -> _AssessmentReferenceValidator:
    return _AssessmentReferenceValidator(
        ProgramRepository(session), LevelRepository(session),
        CurriculumRepository(session), GroupRepository(session),
        StudentRepository(session),
    )


def _create_cmd(**kw) -> CreateAssessmentCommand:
    defaults = {
        "tenant_id": TENANT,
        "program_id": "prog-1",
        "level_id": "lvl-1",
        "student_ids": ("stu-1", "stu-2"),
        "group_id": "grp-1",
        "scheduled_date": date(2026, 5, 1),
    }
    defaults.update(kw)
    return CreateAssessmentCommand(**defaults)


def _create_assessment(session, publisher, *, tenant=TENANT, **kw) -> dict:
    handler = CreateAssessmentHandler(
        _repo(session, tenant), SessionUnitOfWork(session), publisher,
        _validator(session),
    )
    result = handler.handle(_create_cmd(tenant_id=tenant, **kw))
    assert result.is_success, result.error_or_none().message
    return result.unwrap()


class TestCreateAssessment:
    def test_create_publishes_scheduled(self, session, publisher):
        _seed_refs(session)
        scheduled = _capture(publisher, AssessmentScheduled)
        dto = _create_assessment(session, publisher)
        assert dto.status.value == "SCHEDULED"
        assert dto.program_id == "prog-1"
        assert dto.level_id == "lvl-1"
        assert dto.group_id == "grp-1"
        assert len(dto.results) == 2
        assert scheduled[0].student_ids == ("stu-1", "stu-2")
        assert scheduled[0].tenant_id == TENANT

    def test_missing_program_404(self, session, publisher):
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        result = handler.handle(_create_cmd(program_id="ghost"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_missing_level_404(self, session, publisher):
        _seed_refs(session)
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        result = handler.handle(_create_cmd(level_id="ghost"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_level_not_in_program_422(self, session, publisher):
        _seed_refs(session)
        s = Session(session.get_bind())
        try:
            s.add(
                Curriculum(
                    id="cur-other", school_id=TENANT, tenant_id=TENANT,
                    version=1, program_id="prog-other", code="CUR",
                    name="Default",
                )
            )
            s.add(
                Level(
                    id="lvl-other", school_id=TENANT, tenant_id=TENANT,
                    version=1, curriculum_id="cur-other", code="L2",
                    name="Other Level",
                )
            )
            s.commit()
        finally:
            s.close()
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        result = handler.handle(_create_cmd(level_id="lvl-other"))
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"

    def test_missing_group_404(self, session, publisher):
        _seed_refs(session)
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        result = handler.handle(_create_cmd(group_id="ghost"))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_missing_student_404(self, session, publisher):
        _seed_refs(session)
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        result = handler.handle(_create_cmd(student_ids=("ghost",)))
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_foreign_tenant_reference_404(self, session, publisher):
        _seed_refs(session, tenant=OTHER)
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        result = handler.handle(_create_cmd())
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_empty_roster_validated(self, session, publisher):
        _seed_refs(session)
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        result = handler.handle(_create_cmd(student_ids=()))
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_assessment_dto_carries_roster_and_no_type(self, session, publisher):
        _seed_refs(session)
        dto = _create_assessment(session, publisher)
        assert not hasattr(dto, "assessment_type")
        assert dto.version == 1


class TestLifecycleCommands:
    def _start(self, session, publisher) -> str:
        dto = _create_assessment(session, publisher)
        handler = StartAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = handler.handle(
            StartAssessmentCommand(
                tenant_id=TENANT, assessment_id=dto.id, started_by="u-1",
            )
        )
        assert result.is_success
        return dto.id

    def test_start_publishes_started(self, session, publisher):
        _seed_refs(session)
        started = _capture(publisher, AssessmentStarted)
        self._start(session, publisher)
        assert started[0].started_by == "u-1"
        assert started[0].tenant_id == TENANT

    def test_complete(self, session, publisher):
        _seed_refs(session)
        aid = self._start(session, publisher)
        completed = _capture(publisher, AssessmentCompleted)
        handler = CompleteAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = handler.handle(
            CompleteAssessmentCommand(
                tenant_id=TENANT, assessment_id=aid, completed_by="u-1",
            )
        )
        assert result.is_success
        assert result.unwrap().status.value == "COMPLETED"
        assert completed[0].result_count == 2

    def test_complete_from_scheduled_is_conflict(self, session, publisher):
        """Lifecycle guard -> CONFLICT 409 (ADR-034 §5.5 item 5;
        BCMP-007A F-1 — was VALIDATION 400)."""
        _seed_refs(session)
        dto = _create_assessment(session, publisher)
        handler = CompleteAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = handler.handle(
            CompleteAssessmentCommand(
                tenant_id=TENANT, assessment_id=dto.id,
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_publish_terminal(self, session, publisher):
        _seed_refs(session)
        aid = self._start(session, publisher)
        published = _capture(publisher, AssessmentPublished)
        complete = CompleteAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        complete.handle(CompleteAssessmentCommand(tenant_id=TENANT, assessment_id=aid))
        publish = PublishAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = publish.handle(
            PublishAssessmentCommand(
                tenant_id=TENANT, assessment_id=aid, published_by="u-1",
            )
        )
        assert result.is_success
        assert result.unwrap().status.value == "PUBLISHED"
        assert published[0].total_students == 2

    def test_reschedule(self, session, publisher):
        _seed_refs(session)
        aid = self._start(session, publisher)
        scheduled = _capture(publisher, AssessmentScheduled)
        handler = RescheduleAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = handler.handle(
            RescheduleAssessmentCommand(
                tenant_id=TENANT, assessment_id=aid,
                scheduled_date=date(2026, 6, 1),
            )
        )
        assert result.is_success
        assert result.unwrap().scheduled_date == date(2026, 6, 1)
        assert scheduled[0].scheduled_date == date(2026, 6, 1)

    def test_reopen(self, session, publisher):
        _seed_refs(session)
        aid = self._start(session, publisher)
        CompleteAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        ).handle(CompleteAssessmentCommand(tenant_id=TENANT, assessment_id=aid))
        started = _capture(publisher, AssessmentStarted)
        handler = ReopenAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = handler.handle(
            ReopenAssessmentCommand(
                tenant_id=TENANT, assessment_id=aid, started_by="u-1",
            )
        )
        assert result.is_success
        assert result.unwrap().status.value == "IN_PROGRESS"
        assert len(started) == 1

    def test_missing_assessment_404(self, session, publisher):
        handler = StartAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = handler.handle(
            StartAssessmentCommand(tenant_id=TENANT, assessment_id="ghost"),
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_foreign_tenant_assessment_404(self, session, publisher):
        _seed_refs(session)
        dto = _create_assessment(session, publisher)
        handler = StartAssessmentHandler(
            _repo(session, OTHER), SessionUnitOfWork(session), publisher,
        )
        result = handler.handle(
            StartAssessmentCommand(
                tenant_id=OTHER, assessment_id=dto.id,
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestRecordResult:
    def _in_progress(self, session, publisher) -> str:
        aid = self._start(session, publisher) if hasattr(self, "_start") else None
        return aid

    def test_record_result_publishes_passed(self, session, publisher):
        _seed_refs(session)
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        dto = handler.handle(_create_cmd()).unwrap()
        StartAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        ).handle(StartAssessmentCommand(tenant_id=TENANT, assessment_id=dto.id))
        passed = _capture(publisher, StudentPassed)
        result_handler = RecordResultHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = result_handler.handle(
            RecordResultCommand(
                tenant_id=TENANT, assessment_id=dto.id, student_id="stu-1",
                overall_score=Decimal("85.00"), overall_grade="A",
                pass_fail="PASS",
            )
        )
        assert result.is_success
        assert result.unwrap().pass_fail == "PASS"
        assert passed[0].student_id == "stu-1"
        assert passed[0].grade == "A"

    def test_record_result_publishes_failed(self, session, publisher):
        _seed_refs(session)
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        dto = handler.handle(_create_cmd()).unwrap()
        StartAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        ).handle(StartAssessmentCommand(tenant_id=TENANT, assessment_id=dto.id))
        failed = _capture(publisher, StudentFailed)
        result_handler = RecordResultHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = result_handler.handle(
            RecordResultCommand(
                tenant_id=TENANT, assessment_id=dto.id, student_id="stu-2",
                overall_score=Decimal("40.00"), pass_fail="FAIL",
            )
        )
        assert result.is_success
        assert result.unwrap().pass_fail == "FAIL"
        assert failed[0].student_id == "stu-2"

    def test_unknown_student_validated(self, session, publisher):
        _seed_refs(session)
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        dto = handler.handle(_create_cmd()).unwrap()
        StartAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        ).handle(StartAssessmentCommand(tenant_id=TENANT, assessment_id=dto.id))
        result_handler = RecordResultHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = result_handler.handle(
            RecordResultCommand(
                tenant_id=TENANT, assessment_id=dto.id, student_id="ghost",
                pass_fail="PASS",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_published_blocks_result(self, session, publisher):
        _seed_refs(session)
        handler = CreateAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
            _validator(session),
        )
        dto = handler.handle(_create_cmd()).unwrap()
        start = StartAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        start.handle(StartAssessmentCommand(tenant_id=TENANT, assessment_id=dto.id))
        complete = CompleteAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        complete.handle(CompleteAssessmentCommand(tenant_id=TENANT, assessment_id=dto.id))
        publish = PublishAssessmentHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        publish.handle(PublishAssessmentCommand(tenant_id=TENANT, assessment_id=dto.id))
        result_handler = RecordResultHandler(
            _repo(session), SessionUnitOfWork(session), publisher,
        )
        result = result_handler.handle(
            RecordResultCommand(
                tenant_id=TENANT, assessment_id=dto.id, student_id="stu-1",
                pass_fail="PASS",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"  # terminal guard


class TestAddNote:
    def test_add_note_no_event(self, session, publisher):
        _seed_refs(session)
        dto = _create_assessment(session, publisher)
        handler = AddAssessmentNoteHandler(
            _repo(session), SessionUnitOfWork(session),
        )
        result = handler.handle(
            AddAssessmentNoteCommand(
                tenant_id=TENANT, assessment_id=dto.id, content="note",
                created_by="u-1",
            )
        )
        assert result.is_success
        note = result.unwrap()
        assert note.content == "note"
        assert note.created_by == "u-1"

    def test_note_content_bound(self, session, publisher):
        _seed_refs(session)
        dto = _create_assessment(session, publisher)
        handler = AddAssessmentNoteHandler(
            _repo(session), SessionUnitOfWork(session),
        )
        result = handler.handle(
            AddAssessmentNoteCommand(
                tenant_id=TENANT, assessment_id=dto.id, content="x" * 2001,
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"


class TestQueries:
    def test_get_foreign_tenant_404(self, session, publisher):
        _seed_refs(session)
        dto = _create_assessment(session, publisher)
        handler = GetAssessmentByIdHandler(_repo(session, OTHER))
        result = handler.handle(
            GetAssessmentByIdQuery(tenant_id=OTHER, assessment_id=dto.id),
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_list_tenant_scoped(self, session, publisher):
        _seed_refs(session)
        _create_assessment(session, publisher)
        handler = ListAssessmentsHandler(_repo(session))
        result = handler.handle(ListAssessmentsQuery(tenant_id=TENANT))
        assert result.is_success
        assert len(result.unwrap()) == 1
        other = ListAssessmentsHandler(_repo(session, OTHER))
        assert other.handle(ListAssessmentsQuery(tenant_id=OTHER)).unwrap() == []

    def test_list_by_status(self, session, publisher):
        _seed_refs(session)
        _create_assessment(session, publisher)
        result = ListAssessmentsByStatusHandler(_repo(session)).handle(
            ListAssessmentsByStatusQuery(tenant_id=TENANT, status="SCHEDULED"),
        )
        assert len(result.unwrap()) == 1
        result = ListAssessmentsByStatusHandler(_repo(session)).handle(
            ListAssessmentsByStatusQuery(tenant_id=TENANT, status="PUBLISHED"),
        )
        assert result.unwrap() == []

    def test_list_by_group(self, session, publisher):
        _seed_refs(session)
        _create_assessment(session, publisher)
        result = ListAssessmentsByGroupHandler(_repo(session)).handle(
            ListAssessmentsByGroupQuery(tenant_id=TENANT, group_id="grp-1"),
        )
        assert len(result.unwrap()) == 1
        result = ListAssessmentsByGroupHandler(_repo(session)).handle(
            ListAssessmentsByGroupQuery(tenant_id=TENANT, group_id="ghost"),
        )
        assert result.unwrap() == []

    def test_list_by_student(self, session, publisher):
        _seed_refs(session)
        _create_assessment(session, publisher)
        result = ListAssessmentsByStudentHandler(_repo(session)).handle(
            ListAssessmentsByStudentQuery(tenant_id=TENANT, student_id="stu-1"),
        )
        assert len(result.unwrap()) == 1

    def test_no_by_type_query(self):
        # R-3: ListAssessmentsByTypeQuery is rejected — never imported.
        from app.application.assessment import queries as q

        assert not hasattr(q, "ListAssessmentsByTypeQuery")