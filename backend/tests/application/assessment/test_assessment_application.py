from __future__ import annotations

from decimal import Decimal

from app.application.assessment.commands import (
    AddNoteCommand,
    CompleteAssessmentCommand,
    CreateAssessmentCommand,
    PublishAssessmentCommand,
    RecordResultCommand,
    ReopenAssessmentCommand,
    RescheduleAssessmentCommand,
    StartAssessmentCommand,
)
from app.application.assessment.handlers import (
    AddNoteHandler,
    CompleteAssessmentHandler,
    CreateAssessmentHandler,
    GetAssessmentByIdHandler,
    ListAssessmentsByGroupHandler,
    ListAssessmentsByStatusHandler,
    ListAssessmentsByStudentHandler,
    ListAssessmentsByTypeHandler,
    ListAssessmentsHandler,
    PublishAssessmentHandler,
    RecordResultHandler,
    ReopenAssessmentHandler,
    RescheduleAssessmentHandler,
    StartAssessmentHandler,
)
from app.application.assessment.queries import (
    GetAssessmentByIdQuery,
    ListAssessmentsByGroupQuery,
    ListAssessmentsByStatusQuery,
    ListAssessmentsByStudentQuery,
    ListAssessmentsByTypeQuery,
    ListAssessmentsQuery,
)
from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.repositories import AssessmentRepository
from app.domains.assessment.value_objects.grade import Grade


class InMemoryAssessmentRepository(AssessmentRepository):
    def __init__(self) -> None:
        self._store: dict[str, Assessment] = {}

    def next_id(self) -> str:
        from uuid import uuid4
        return str(uuid4())

    def add(self, assessment: Assessment) -> None:
        self._store[assessment.id] = assessment

    def get_by_id(self, assessment_id: str) -> Assessment | None:
        return self._store.get(assessment_id)

    def exists_by_id(self, id: str) -> bool:
        return id in self._store

    def update(self, assessment: Assessment) -> None:
        self._store[assessment.id] = assessment

    def list_all(self) -> list[Assessment]:
        return list(self._store.values())

    def list_by_status(self, status: str) -> list[Assessment]:
        return [a for a in self._store.values() if a.status == status]

    def list_by_type(self, assessment_type: str) -> list[Assessment]:
        return [a for a in self._store.values() if a.assessment_type == assessment_type]

    def list_by_group(self, group_id: str) -> list[Assessment]:
        return [a for a in self._store.values() if a.group_id == group_id]

    def list_by_student(self, student_id: str) -> list[Assessment]:
        return [a for a in self._store.values() if any(r.student_id == student_id for r in a.results)]

    def get(self, object_id: str) -> Assessment | None:
        return self.get_by_id(object_id)

    def remove(self, assessment: Assessment) -> None:
        self._store.pop(assessment.id, None)

    def exists(self, **filters: object) -> bool:
        for a in self._store.values():
            match = True
            for col, val in filters.items():
                if getattr(a, col, None) != val:
                    match = False
                    break
            if match:
                return True
        return False


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.committed = False

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        pass

    def flush(self) -> None:
        pass


class FakeEventPublisher:
    def __init__(self) -> None:
        self.published_events: list = []

    def publish(self, event: object) -> None:
        self.published_events.append(event)

    def publish_many(self, events: list) -> None:
        self.published_events.extend(events)

    def subscribe(self, event_type: type, handler: object) -> None:
        pass


class TestCreateAssessmentHandler:
    def test_creates_assessment(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            CreateAssessmentCommand(
                assessment_type="UNIT_TEST",
                program_id="p1",
                level_id="l1",
                student_ids=["s1", "s2"],
                scheduled_date="2026-08-01",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.assessment_type == "UNIT_TEST"
        assert dto.program_id == "p1"
        assert dto.level_id == "l1"
        assert dto.status == "SCHEDULED"
        assert dto.version == 1
        assert uow.committed
        assert len(dto.results) == 2

    def test_publishes_events(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateAssessmentHandler(repo, uow, publisher)

        handler.handle(
            CreateAssessmentCommand(
                assessment_type="UNIT_TEST",
                program_id="p1",
                level_id="l1",
                student_ids=["s1"],
            )
        )

        assert len(publisher.published_events) == 1

    def test_rejects_invalid_type(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            CreateAssessmentCommand(
                assessment_type="INVALID",
                program_id="p1",
                level_id="l1",
                student_ids=["s1"],
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "INVALID_RESULT"


class TestStartAssessmentHandler:
    def test_starts_assessment(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = StartAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            StartAssessmentCommand(
                assessment_id=assessment.id, started_by="teacher1"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "IN_PROGRESS"

    def test_not_found(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = StartAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            StartAssessmentCommand(
                assessment_id="not-found", started_by="teacher1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_from_terminal(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher1")
        assessment.pull_events()
        grade = Grade(value="B")
        assessment.record_result(
            student_id="s1",
            score=Decimal(85),
            grade=grade,
            recorded_by="teacher1",
        )
        assessment.complete(completed_by="teacher1")
        assessment.pull_events()
        assessment.publish(published_by="admin")
        assessment.pull_events()
        repo.add(assessment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = StartAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            StartAssessmentCommand(
                assessment_id=assessment.id, started_by="teacher1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


class TestRecordResultHandler:
    def test_records_result(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher1")
        assessment.pull_events()
        repo.add(assessment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordResultHandler(repo, uow, publisher)

        result = handler.handle(
            RecordResultCommand(
                assessment_id=assessment.id,
                student_id="s1",
                score=Decimal(85),
                grade="B",
                recorded_by="teacher1",
            )
        )

        assert result.is_success
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordResultHandler(repo, uow, publisher)

        result = handler.handle(
            RecordResultCommand(
                assessment_id="not-found",
                student_id="s1",
                score=Decimal(85),
                grade="B",
                recorded_by="teacher1",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_unknown_student(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher1")
        assessment.pull_events()
        repo.add(assessment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordResultHandler(repo, uow, publisher)

        result = handler.handle(
            RecordResultCommand(
                assessment_id=assessment.id,
                student_id="unknown",
                score=Decimal(85),
                grade="B",
                recorded_by="teacher1",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "INVALID_RESULT"


class TestCompleteAssessmentHandler:
    def test_completes(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1",
            score=Decimal(85),
            grade=Grade(value="B"),
            recorded_by="teacher1",
        )
        repo.add(assessment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CompleteAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            CompleteAssessmentCommand(
                assessment_id=assessment.id, completed_by="teacher1"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "COMPLETED"

    def test_not_found(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CompleteAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            CompleteAssessmentCommand(
                assessment_id="not-found", completed_by="teacher1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestPublishAssessmentHandler:
    def test_publishes(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1",
            score=Decimal(85),
            grade=Grade(value="B"),
            recorded_by="teacher1",
        )
        assessment.complete(completed_by="teacher1")
        assessment.pull_events()
        repo.add(assessment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PublishAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            PublishAssessmentCommand(
                assessment_id=assessment.id, published_by="admin"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "PUBLISHED"

    def test_not_found(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PublishAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            PublishAssessmentCommand(
                assessment_id="not-found", published_by="admin"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestRescheduleAssessmentHandler:
    def test_reschedules(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher1")
        assessment.pull_events()
        repo.add(assessment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RescheduleAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            RescheduleAssessmentCommand(assessment_id=assessment.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "SCHEDULED"

    def test_not_found(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RescheduleAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            RescheduleAssessmentCommand(assessment_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestReopenAssessmentHandler:
    def test_reopens(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1",
            score=Decimal(85),
            grade=Grade(value="B"),
            recorded_by="teacher1",
        )
        assessment.complete(completed_by="teacher1")
        assessment.pull_events()
        repo.add(assessment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ReopenAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            ReopenAssessmentCommand(
                assessment_id=assessment.id, started_by="teacher1"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "IN_PROGRESS"

    def test_not_found(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ReopenAssessmentHandler(repo, uow, publisher)

        result = handler.handle(
            ReopenAssessmentCommand(
                assessment_id="not-found", started_by="teacher1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestAddNoteHandler:
    def test_adds_note(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AddNoteHandler(repo, uow, publisher)

        result = handler.handle(
            AddNoteCommand(
                assessment_id=assessment.id,
                author="teacher1",
                content="Great progress",
                category="feedback",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert len(dto.notes) == 1

    def test_not_found(self):
        repo = InMemoryAssessmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AddNoteHandler(repo, uow, publisher)

        result = handler.handle(
            AddNoteCommand(
                assessment_id="not-found",
                author="teacher1",
                content="Great progress",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestGetAssessmentByIdHandler:
    def test_returns_assessment(self):
        repo = InMemoryAssessmentRepository()
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)
        handler = GetAssessmentByIdHandler(repo)

        result = handler.handle(
            GetAssessmentByIdQuery(assessment_id=assessment.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == assessment.id
        assert dto.assessment_type == "UNIT_TEST"

    def test_returns_failure_when_not_found(self):
        repo = InMemoryAssessmentRepository()
        handler = GetAssessmentByIdHandler(repo)

        result = handler.handle(
            GetAssessmentByIdQuery(assessment_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestListAssessmentsHandler:
    def test_returns_all(self):
        repo = InMemoryAssessmentRepository()
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)
        handler = ListAssessmentsHandler(repo)

        result = handler.handle(ListAssessmentsQuery())

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 2

    def test_returns_empty(self):
        repo = InMemoryAssessmentRepository()
        handler = ListAssessmentsHandler(repo)

        result = handler.handle(ListAssessmentsQuery())

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 0


class TestListAssessmentsByStatusHandler:
    def test_returns_filtered(self):
        repo = InMemoryAssessmentRepository()
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            student_ids=["s2"],
        )
        a2.pull_events()
        a1.start(started_by="teacher1")
        a1.pull_events()
        repo.add(a1)
        repo.add(a2)
        handler = ListAssessmentsByStatusHandler(repo)

        result = handler.handle(
            ListAssessmentsByStatusQuery(status="IN_PROGRESS")
        )

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == a1.id


class TestListAssessmentsByTypeHandler:
    def test_returns_filtered(self):
        repo = InMemoryAssessmentRepository()
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)
        handler = ListAssessmentsByTypeHandler(repo)

        result = handler.handle(
            ListAssessmentsByTypeQuery(assessment_type="UNIT_TEST")
        )

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == a1.id


class TestListAssessmentsByGroupHandler:
    def test_returns_filtered(self):
        repo = InMemoryAssessmentRepository()
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            group_id="g1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            group_id="g2",
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)
        handler = ListAssessmentsByGroupHandler(repo)

        result = handler.handle(
            ListAssessmentsByGroupQuery(group_id="g1")
        )

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == a1.id


class TestListAssessmentsByStudentHandler:
    def test_returns_filtered(self):
        repo = InMemoryAssessmentRepository()
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)
        handler = ListAssessmentsByStudentHandler(repo)

        result = handler.handle(
            ListAssessmentsByStudentQuery(student_id="s1")
        )

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1

