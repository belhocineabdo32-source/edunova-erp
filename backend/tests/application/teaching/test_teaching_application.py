from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.application.teaching.commands import (
    AddLessonNoteCommand,
    CancelLessonCommand,
    CompleteLessonCommand,
    CreateLessonCommand,
    PostponeLessonCommand,
    ReplaceTeacherCommand,
    RescheduleLessonCommand,
    StartLessonCommand,
)
from app.application.teaching.handlers import (
    AddLessonNoteHandler,
    CancelLessonHandler,
    CompleteLessonHandler,
    CreateLessonHandler,
    GetLessonByIdHandler,
    ListCompletedLessonsHandler,
    ListLessonsByGroupHandler,
    ListLessonsByStatusHandler,
    ListLessonsByTeacherHandler,
    ListLessonsHandler,
    PostponeLessonHandler,
    ReplaceTeacherHandler,
    RescheduleLessonHandler,
    StartLessonHandler,
)
from app.application.teaching.queries import (
    GetLessonByIdQuery,
    ListCompletedLessonsQuery,
    ListLessonsByGroupQuery,
    ListLessonsByStatusQuery,
    ListLessonsByTeacherQuery,
    ListLessonsQuery,
)
from app.domains.teaching.entities.lesson import Lesson
from app.domains.teaching.events import (
    LessonCompleted,
    LevelCompleted,
    LevelMidpoint,
    UnitCompleted,
)
from app.domains.teaching.repositories import LessonRepository


class InMemoryLessonRepository(LessonRepository):
    def __init__(self) -> None:
        self._store: dict[str, Lesson] = {}

    def next_id(self) -> str:
        return str(uuid.uuid4())

    def add(self, lesson: Lesson) -> None:
        self._store[lesson.id] = lesson

    def get_by_id(self, lesson_id: str) -> Lesson | None:
        return self._store.get(lesson_id)

    def exists_by_id(self, id: str) -> bool:
        return id in self._store

    def update(self, lesson: Lesson) -> None:
        self._store[lesson.id] = lesson

    @staticmethod
    def _in_range(lesson: Lesson, date_from, date_to) -> bool:
        # ACT-09 parity with the SQL repository: inclusive bounds; a lesson
        # with no date is never inside a bounded range.
        if date_from is None and date_to is None:
            return True
        if lesson.date is None:
            return False
        day = lesson.date.date()
        if date_from is not None and day < date_from:
            return False
        if date_to is not None and day > date_to:
            return False
        return True

    def list_all(self, date_from=None, date_to=None) -> list[Lesson]:
        return [
            lesson for lesson in self._store.values()
            if self._in_range(lesson, date_from, date_to)
        ]

    def list_by_group(self, group_id: str, date_from=None, date_to=None) -> list[Lesson]:
        return [
            lesson for lesson in self._store.values()
            if lesson.group_id == group_id
            and self._in_range(lesson, date_from, date_to)
        ]

    def list_by_teacher(self, teacher_id: str, date_from=None, date_to=None) -> list[Lesson]:
        return [
            lesson for lesson in self._store.values()
            if lesson.teacher_id == teacher_id
            and self._in_range(lesson, date_from, date_to)
        ]

    def list_by_status(self, status: str, date_from=None, date_to=None) -> list[Lesson]:
        return [
            lesson for lesson in self._store.values()
            if lesson.status == status
            and self._in_range(lesson, date_from, date_to)
        ]

    def count_completed_in_level(self, program_code: str, level_code: str) -> int:
        return sum(
            1 for lesson in self._store.values()
            if lesson.status == "COMPLETED"
            and lesson.program_code == program_code
            and lesson.level_code == level_code
        )

    def get(self, object_id: str) -> Lesson | None:
        return self.get_by_id(object_id)

    def remove(self, lesson: Lesson) -> None:
        self._store.pop(lesson.id, None)

    def exists(self, **filters: object) -> bool:
        for lesson in self._store.values():
            match = True
            for col, val in filters.items():
                if getattr(lesson, col, None) != val:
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


class TestCreateLessonHandler:
    def test_creates_lesson(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateLessonHandler(repo, uow, publisher)

        result = handler.handle(
            CreateLessonCommand(
                group_id="g1",
                lesson_number=1,
                level_code="L1",
                program_code="P1",
                teacher_id="t1",
                teacher_name="Teacher One",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.group_id == "g1"
        assert dto.lesson_number == 1
        assert dto.level_code == "L1"
        assert dto.program_code == "P1"
        assert dto.teacher_id == "t1"
        assert dto.teacher_name == "Teacher One"
        assert dto.status == "SCHEDULED"
        assert dto.version == 1
        assert uow.committed

    def test_publishes_events(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateLessonHandler(repo, uow, publisher)

        handler.handle(
            CreateLessonCommand(
                group_id="g1",
                lesson_number=1,
                level_code="L1",
                program_code="P1",
                teacher_id="t1",
                teacher_name="Teacher One",
            )
        )

        assert len(publisher.published_events) == 1

    def test_validation_error(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateLessonHandler(repo, uow, publisher)

        result = handler.handle(
            CreateLessonCommand(
                group_id="g1",
                lesson_number=0,
                level_code="L1",
                program_code="P1",
                teacher_id="t1",
                teacher_name="Teacher One",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"


class TestStartLessonHandler:
    def test_starts_lesson(self):
        repo = InMemoryLessonRepository()
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = StartLessonHandler(repo, uow, publisher)

        result = handler.handle(StartLessonCommand(lesson_id=lesson.id))

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "IN_PROGRESS"

    def test_not_found(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = StartLessonHandler(repo, uow, publisher)

        result = handler.handle(StartLessonCommand(lesson_id="not-found"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_wrong_state(self):
        repo = InMemoryLessonRepository()
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        lesson.begin()
        lesson.pull_events()
        lesson.complete(topic="T", materials_covered="M", teacher_id="t1")
        repo.add(lesson)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = StartLessonHandler(repo, uow, publisher)

        result = handler.handle(StartLessonCommand(lesson_id=lesson.id))

        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


class TestCompleteLessonHandler:
    def test_completes_lesson(self):
        repo = InMemoryLessonRepository()
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        lesson.begin()
        lesson.pull_events()
        repo.add(lesson)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CompleteLessonHandler(repo, uow, publisher, tenant_id="tenant-1")

        result = handler.handle(
            CompleteLessonCommand(
                lesson_id=lesson.id,
                topic="Algebra",
                materials_covered="Book1",
                teacher_id="t1",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "COMPLETED"
        assert dto.topic == "Algebra"
        assert dto.materials_covered == "Book1"

    def test_not_found(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CompleteLessonHandler(repo, uow, publisher, tenant_id="tenant-1")

        result = handler.handle(
            CompleteLessonCommand(
                lesson_id="not-found", topic="T", materials_covered="M"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestCompleteLessonHandlerEventContractV2:
    """Teaching Event Contract v2 (TEACH-002): the three integration events
    (UnitCompleted, LevelMidpoint, LevelCompleted) carry event_version=2 and
    tenant_id populated from the authenticated tenant context via
    application-layer enrichment. The six internal events remain v1 and
    tenant-free; the Lesson aggregate stays untouched."""

    def _complete_lesson(
        self,
        tenant_id="tenant-1",
        *,
        lesson_number=1,
        unit_number=None,
        unit_last_lesson_number=None,
        level_last_lesson_number=None,
    ):
        repo = InMemoryLessonRepository()
        lesson = Lesson.create(
            group_id="g1",
            lesson_number=lesson_number,
            level_code="L1",
            program_code="P1",
            teacher_id="t1",
            teacher_name="T1",
            unit_number=unit_number,
            unit_last_lesson_number=unit_last_lesson_number,
            level_last_lesson_number=level_last_lesson_number,
        )
        lesson.pull_events()
        lesson.begin()
        lesson.pull_events()
        repo.add(lesson)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CompleteLessonHandler(repo, uow, publisher, tenant_id=tenant_id)

        result = handler.handle(
            CompleteLessonCommand(
                lesson_id=lesson.id,
                topic="Algebra",
                materials_covered="Book1",
                teacher_id="t1",
            )
        )

        assert result.is_success
        return publisher.published_events

    def test_unit_completed_is_v2_with_tenant_id(self):
        events = self._complete_lesson(
            tenant_id="tenant-42",
            unit_number=1,
            unit_last_lesson_number=1,
            level_last_lesson_number=1,
        )
        unit = next(e for e in events if isinstance(e, UnitCompleted))
        assert unit.event_version == 2
        assert unit.tenant_id == "tenant-42"

    def test_level_completed_is_v2_with_tenant_id(self):
        events = self._complete_lesson(
            tenant_id="tenant-42",
            unit_number=1,
            unit_last_lesson_number=1,
            level_last_lesson_number=1,
        )
        level = next(e for e in events if isinstance(e, LevelCompleted))
        assert level.event_version == 2
        assert level.tenant_id == "tenant-42"

    def test_level_midpoint_is_v2_with_tenant_id(self):
        events = self._complete_lesson(
            lesson_number=2, unit_last_lesson_number=2, level_last_lesson_number=5
        )
        midpoint = next(e for e in events if isinstance(e, LevelMidpoint))
        assert midpoint.event_version == 2
        assert midpoint.tenant_id == "tenant-1"

    def test_existing_fields_preserved(self):
        events = self._complete_lesson(
            unit_number=1,
            unit_last_lesson_number=1,
            level_last_lesson_number=1,
        )
        unit = next(e for e in events if isinstance(e, UnitCompleted))
        level = next(e for e in events if isinstance(e, LevelCompleted))
        assert unit.lesson_id
        assert unit.program_code == "P1"
        assert unit.level_code == "L1"
        assert unit.unit_number == 1
        assert unit.completed_at is not None
        assert level.lesson_id
        assert level.program_code == "P1"
        assert level.level_code == "L1"
        assert level.completed_at is not None

    def test_internal_events_remain_v1_without_tenant_id(self):
        events = self._complete_lesson(
            unit_number=1,
            unit_last_lesson_number=1,
            level_last_lesson_number=1,
        )
        completed = next(e for e in events if isinstance(e, LessonCompleted))
        assert completed.event_version == 1
        assert not hasattr(completed, "tenant_id")

    def test_tenant_id_not_fabricated_from_arbitrary_data(self):
        events = self._complete_lesson(
            tenant_id="tenant-7",
            unit_number=1,
            unit_last_lesson_number=1,
        )
        unit = next(e for e in events if isinstance(e, UnitCompleted))
        assert unit.tenant_id == "tenant-7"
        assert unit.tenant_id != ""


class TestCancelLessonHandler:
    def test_cancels_lesson(self):
        repo = InMemoryLessonRepository()
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CancelLessonHandler(repo, uow, publisher)

        result = handler.handle(
            CancelLessonCommand(lesson_id=lesson.id, reason="No teacher")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "CANCELLED"

    def test_not_found(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CancelLessonHandler(repo, uow, publisher)

        result = handler.handle(CancelLessonCommand(lesson_id="not-found"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestPostponeLessonHandler:
    def test_postpones_lesson(self):
        repo = InMemoryLessonRepository()
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PostponeLessonHandler(repo, uow, publisher)

        result = handler.handle(
            PostponeLessonCommand(lesson_id=lesson.id, reason="Holiday")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "POSTPONED"

    def test_not_found(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PostponeLessonHandler(repo, uow, publisher)

        result = handler.handle(PostponeLessonCommand(lesson_id="not-found"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestRescheduleLessonHandler:
    def test_reschedules_lesson(self):
        repo = InMemoryLessonRepository()
        now = datetime.now(timezone.utc)
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        lesson.postpone()
        lesson.pull_events()
        repo.add(lesson)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RescheduleLessonHandler(repo, uow, publisher)

        result = handler.handle(
            RescheduleLessonCommand(
                lesson_id=lesson.id, date=now, start_time=now
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "SCHEDULED"

    def test_not_found(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RescheduleLessonHandler(repo, uow, publisher)

        result = handler.handle(
            RescheduleLessonCommand(
                lesson_id="not-found",
                date=datetime.now(timezone.utc),
                start_time=datetime.now(timezone.utc),
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestReplaceTeacherHandler:
    def test_replaces_teacher(self):
        repo = InMemoryLessonRepository()
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ReplaceTeacherHandler(repo, uow, publisher)

        result = handler.handle(
            ReplaceTeacherCommand(
                lesson_id=lesson.id,
                substitute_teacher_id="t2",
                substitute_teacher_name="Teacher Two",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.substitute_teacher_id == "t2"
        assert dto.substitute_teacher_name == "Teacher Two"

    def test_not_found(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ReplaceTeacherHandler(repo, uow, publisher)

        result = handler.handle(
            ReplaceTeacherCommand(
                lesson_id="not-found",
                substitute_teacher_id="t2",
                substitute_teacher_name="Teacher Two",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestAddLessonNoteHandler:
    def test_adds_note(self):
        repo = InMemoryLessonRepository()
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AddLessonNoteHandler(repo, uow, publisher)

        result = handler.handle(
            AddLessonNoteCommand(
                lesson_id=lesson.id, note="Good progress"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.teacher_notes == "Good progress"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryLessonRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AddLessonNoteHandler(repo, uow, publisher)

        result = handler.handle(
            AddLessonNoteCommand(lesson_id="not-found", note="Note")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestGetLessonByIdHandler:
    def test_returns_lesson(self):
        repo = InMemoryLessonRepository()
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        handler = GetLessonByIdHandler(repo)

        result = handler.handle(GetLessonByIdQuery(lesson_id=lesson.id))

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == lesson.id
        assert dto.group_id == "g1"

    def test_returns_failure_when_not_found(self):
        repo = InMemoryLessonRepository()
        handler = GetLessonByIdHandler(repo)

        result = handler.handle(GetLessonByIdQuery(lesson_id="not-found"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestListLessonsHandler:
    def test_returns_all(self):
        repo = InMemoryLessonRepository()
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l2 = Lesson.create(
            group_id="g2", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t2", teacher_name="T2",
        )
        l2.pull_events()
        repo.add(l1)
        repo.add(l2)
        handler = ListLessonsHandler(repo)

        result = handler.handle(ListLessonsQuery())

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 2

    def test_returns_empty(self):
        repo = InMemoryLessonRepository()
        handler = ListLessonsHandler(repo)

        result = handler.handle(ListLessonsQuery())

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 0


class TestListLessonsByGroupHandler:
    def test_returns_filtered(self):
        repo = InMemoryLessonRepository()
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l2 = Lesson.create(
            group_id="g2", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t2", teacher_name="T2",
        )
        l2.pull_events()
        repo.add(l1)
        repo.add(l2)
        handler = ListLessonsByGroupHandler(repo)

        result = handler.handle(ListLessonsByGroupQuery(group_id="g1"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == l1.id

    def test_returns_empty_when_none(self):
        repo = InMemoryLessonRepository()
        handler = ListLessonsByGroupHandler(repo)

        result = handler.handle(ListLessonsByGroupQuery(group_id="g1"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 0


class TestListLessonsByTeacherHandler:
    def test_returns_filtered(self):
        repo = InMemoryLessonRepository()
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l2 = Lesson.create(
            group_id="g2", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t2", teacher_name="T2",
        )
        l2.pull_events()
        repo.add(l1)
        repo.add(l2)
        handler = ListLessonsByTeacherHandler(repo)

        result = handler.handle(ListLessonsByTeacherQuery(teacher_id="t1"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == l1.id

    def test_returns_empty_when_none(self):
        repo = InMemoryLessonRepository()
        handler = ListLessonsByTeacherHandler(repo)

        result = handler.handle(ListLessonsByTeacherQuery(teacher_id="t1"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 0


class TestListLessonsByStatusHandler:
    def test_returns_filtered(self):
        repo = InMemoryLessonRepository()
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l1.begin()
        l1.pull_events()
        l2 = Lesson.create(
            group_id="g2", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t2", teacher_name="T2",
        )
        l2.pull_events()
        repo.add(l1)
        repo.add(l2)
        handler = ListLessonsByStatusHandler(repo)

        result = handler.handle(ListLessonsByStatusQuery(status="IN_PROGRESS"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == l1.id

    def test_returns_empty_when_none(self):
        repo = InMemoryLessonRepository()
        handler = ListLessonsByStatusHandler(repo)

        result = handler.handle(ListLessonsByStatusQuery(status="IN_PROGRESS"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 0


class TestListCompletedLessonsHandler:
    def test_returns_count(self):
        repo = InMemoryLessonRepository()
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l1.begin()
        l1.complete(topic="T", materials_covered="M", teacher_id="t1")
        l2 = Lesson.create(
            group_id="g2", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t2", teacher_name="T2",
        )
        l2.pull_events()
        l2.begin()
        l2.complete(topic="T", materials_covered="M", teacher_id="t2")
        repo.add(l1)
        repo.add(l2)
        handler = ListCompletedLessonsHandler(repo)

        result = handler.handle(
            ListCompletedLessonsQuery(program_code="P1", level_code="L1")
        )

        assert result.is_success
        assert result.unwrap() == 2
