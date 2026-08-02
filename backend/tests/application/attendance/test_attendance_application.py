from __future__ import annotations

from datetime import datetime, timezone

from app.application.attendance.commands import (
    AddAttendanceNoteCommand,
    CorrectAttendanceCommand,
    CreateAttendanceSessionCommand,
    LockAttendanceCommand,
    PublishAttendanceCommand,
    RecordAbsentCommand,
    RecordExcusedCommand,
    RecordLateCommand,
    RecordPresentCommand,
    RePublishAttendanceCommand,
    UnlockAttendanceCommand,
)
from app.application.attendance.handlers import (
    AddAttendanceNoteHandler,
    CorrectAttendanceHandler,
    CreateAttendanceSessionHandler,
    GetAttendanceByIdHandler,
    ListAttendanceByGroupHandler,
    ListAttendanceByLessonHandler,
    ListAttendanceByStatusHandler,
    ListAttendanceSessionsHandler,
    ListStudentAttendanceHistoryHandler,
    LockAttendanceHandler,
    PublishAttendanceHandler,
    RecordAbsentHandler,
    RecordExcusedHandler,
    RecordLateHandler,
    RecordPresentHandler,
    RePublishAttendanceHandler,
    UnlockAttendanceHandler,
)
from app.application.attendance.queries import (
    GetAttendanceByIdQuery,
    ListAttendanceByGroupQuery,
    ListAttendanceByLessonQuery,
    ListAttendanceByStatusQuery,
    ListAttendanceSessionsQuery,
    ListStudentAttendanceHistoryQuery,
)
from app.domains.attendance.entities.session_attendance import SessionAttendance
from app.domains.attendance.repositories import AttendanceRepository


class InMemoryAttendanceRepository(AttendanceRepository):
    def __init__(self) -> None:
        self._store: dict[str, SessionAttendance] = {}

    def next_id(self) -> str:
        from uuid import uuid4
        return str(uuid4())

    def add(self, session_obj: SessionAttendance) -> None:
        self._store[session_obj.id] = session_obj

    def get_by_id(self, session_id: str) -> SessionAttendance | None:
        return self._store.get(session_id)

    def exists_by_id(self, id: str) -> bool:
        return id in self._store

    def update(self, session_obj: SessionAttendance) -> None:
        self._store[session_obj.id] = session_obj

    def list_all(self) -> list[SessionAttendance]:
        return list(self._store.values())

    def list_by_group(self, group_id: str) -> list[SessionAttendance]:
        return [s for s in self._store.values() if s.group_id == group_id]

    def list_by_status(self, status: str) -> list[SessionAttendance]:
        return [s for s in self._store.values() if s.status == status]

    def list_by_lesson(self, lesson_id: str) -> list[SessionAttendance]:
        return [s for s in self._store.values() if s.lesson_id == lesson_id]

    def get(self, object_id: str) -> SessionAttendance | None:
        return self.get_by_id(object_id)

    def remove(self, session_obj: SessionAttendance) -> None:
        self._store.pop(session_obj.id, None)

    def exists(self, **filters: object) -> bool:
        for s in self._store.values():
            match = True
            for col, val in filters.items():
                if getattr(s, col, None) != val:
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


class TestCreateAttendanceSessionHandler:
    def test_creates_session(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateAttendanceSessionHandler(repo, uow, publisher)

        result = handler.handle(
            CreateAttendanceSessionCommand(
                lesson_id="l1",
                group_id="g1",
                date=datetime(2026, 8, 1, tzinfo=timezone.utc),
                student_ids=["s1", "s2"],
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.lesson_id == "l1"
        assert dto.group_id == "g1"
        assert dto.status == "RECORDING"
        assert dto.version == 1
        assert uow.committed
        assert len(dto.entries) == 2

    def test_publishes_events(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateAttendanceSessionHandler(repo, uow, publisher)

        handler.handle(
            CreateAttendanceSessionCommand(
                lesson_id="l1",
                group_id="g1",
                date=datetime(2026, 8, 1, tzinfo=timezone.utc),
                student_ids=["s1"],
            )
        )

        assert len(publisher.published_events) == 1


class TestRecordPresentHandler:
    def test_records_present(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordPresentHandler(repo, uow, publisher)

        result = handler.handle(
            RecordPresentCommand(
                session_id=session.id, student_id="s1", recorded_by="teacher1"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        entry = next(e for e in dto.entries if e.student_id == "s1")
        assert entry.status == "PRESENT"

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordPresentHandler(repo, uow, publisher)

        result = handler.handle(
            RecordPresentCommand(
                session_id="not-found", student_id="s1", recorded_by="teacher1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestRecordAbsentHandler:
    def test_records_absent(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordAbsentHandler(repo, uow, publisher)

        result = handler.handle(
            RecordAbsentCommand(
                session_id=session.id, student_id="s1", recorded_by="teacher1", reason="Sick"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        entry = next(e for e in dto.entries if e.student_id == "s1")
        assert entry.status == "ABSENT"

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordAbsentHandler(repo, uow, publisher)

        result = handler.handle(
            RecordAbsentCommand(
                session_id="not-found", student_id="s1", recorded_by="teacher1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestRecordExcusedHandler:
    def test_records_excused(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordExcusedHandler(repo, uow, publisher)

        result = handler.handle(
            RecordExcusedCommand(
                session_id=session.id, student_id="s1", reason="Medical", recorded_by="teacher1"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        entry = next(e for e in dto.entries if e.student_id == "s1")
        assert entry.status == "EXCUSED"

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordExcusedHandler(repo, uow, publisher)

        result = handler.handle(
            RecordExcusedCommand(
                session_id="not-found", student_id="s1", reason="Medical", recorded_by="teacher1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestRecordLateHandler:
    def test_records_late(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordLateHandler(repo, uow, publisher)

        result = handler.handle(
            RecordLateCommand(
                session_id=session.id, student_id="s1", minutes_late=15, recorded_by="teacher1"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        entry = next(e for e in dto.entries if e.student_id == "s1")
        assert entry.status == "LATE"
        assert entry.minutes_late == 15

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordLateHandler(repo, uow, publisher)

        result = handler.handle(
            RecordLateCommand(
                session_id="not-found", student_id="s1", minutes_late=15, recorded_by="teacher1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestPublishAttendanceHandler:
    def test_publishes(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PublishAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            PublishAttendanceCommand(session_id=session.id, published_by="admin")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "PUBLISHED"

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PublishAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            PublishAttendanceCommand(session_id="not-found", published_by="admin")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestCorrectAttendanceHandler:
    def test_corrects(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        session.publish(published_by="admin")
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CorrectAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            CorrectAttendanceCommand(
                session_id=session.id, correction_reason="Wrong status", corrected_by="admin"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "CORRECTED"

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CorrectAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            CorrectAttendanceCommand(
                session_id="not-found", correction_reason="Reason", corrected_by="admin"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestRePublishAttendanceHandler:
    def test_republishes(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        session.publish(published_by="admin")
        session.pull_events()
        session.correct(correction_reason="Wrong", corrected_by="admin")
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RePublishAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            RePublishAttendanceCommand(session_id=session.id, published_by="admin")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "PUBLISHED"

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RePublishAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            RePublishAttendanceCommand(session_id="not-found", published_by="admin")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestLockAttendanceHandler:
    def test_locks(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = LockAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            LockAttendanceCommand(session_id=session.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.is_locked is True

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = LockAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            LockAttendanceCommand(session_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestUnlockAttendanceHandler:
    def test_unlocks(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        session.lock()
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = UnlockAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            UnlockAttendanceCommand(session_id=session.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.is_locked is False

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = UnlockAttendanceHandler(repo, uow, publisher)

        result = handler.handle(
            UnlockAttendanceCommand(session_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestAddAttendanceNoteHandler:
    def test_adds_note(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AddAttendanceNoteHandler(repo, uow, publisher)

        result = handler.handle(
            AddAttendanceNoteCommand(
                session_id=session.id, student_id="s1", note="Follow up required"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        entry = next(e for e in dto.entries if e.student_id == "s1")
        assert entry.note == "Follow up required"

    def test_not_found(self):
        repo = InMemoryAttendanceRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AddAttendanceNoteHandler(repo, uow, publisher)

        result = handler.handle(
            AddAttendanceNoteCommand(
                session_id="not-found", student_id="s1", note="Follow up"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestGetAttendanceByIdHandler:
    def test_returns_session(self):
        repo = InMemoryAttendanceRepository()
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session.pull_events()
        repo.add(session)
        handler = GetAttendanceByIdHandler(repo)

        result = handler.handle(
            GetAttendanceByIdQuery(session_id=session.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == session.id
        assert dto.lesson_id == "l1"

    def test_returns_failure_when_not_found(self):
        repo = InMemoryAttendanceRepository()
        handler = GetAttendanceByIdHandler(repo)

        result = handler.handle(
            GetAttendanceByIdQuery(session_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestListAttendanceSessionsHandler:
    def test_returns_all(self):
        repo = InMemoryAttendanceRepository()
        s1 = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        s1.pull_events()
        s2 = SessionAttendance.create(
            lesson_id="l2", group_id="g2",
            date=datetime(2026, 8, 2, tzinfo=timezone.utc),
            student_ids=["s2"],
        )
        s2.pull_events()
        repo.add(s1)
        repo.add(s2)
        handler = ListAttendanceSessionsHandler(repo)

        result = handler.handle(ListAttendanceSessionsQuery())

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 2

    def test_returns_empty(self):
        repo = InMemoryAttendanceRepository()
        handler = ListAttendanceSessionsHandler(repo)

        result = handler.handle(ListAttendanceSessionsQuery())

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 0


class TestListAttendanceByGroupHandler:
    def test_returns_filtered(self):
        repo = InMemoryAttendanceRepository()
        s1 = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        s1.pull_events()
        s2 = SessionAttendance.create(
            lesson_id="l2", group_id="g2",
            date=datetime(2026, 8, 2, tzinfo=timezone.utc),
            student_ids=["s2"],
        )
        s2.pull_events()
        repo.add(s1)
        repo.add(s2)
        handler = ListAttendanceByGroupHandler(repo)

        result = handler.handle(ListAttendanceByGroupQuery(group_id="g1"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == s1.id


class TestListAttendanceByLessonHandler:
    def test_returns_filtered(self):
        repo = InMemoryAttendanceRepository()
        s1 = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        s1.pull_events()
        s2 = SessionAttendance.create(
            lesson_id="l2", group_id="g2",
            date=datetime(2026, 8, 2, tzinfo=timezone.utc),
            student_ids=["s2"],
        )
        s2.pull_events()
        repo.add(s1)
        repo.add(s2)
        handler = ListAttendanceByLessonHandler(repo)

        result = handler.handle(ListAttendanceByLessonQuery(lesson_id="l1"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == s1.id


class TestListAttendanceByStatusHandler:
    def test_returns_filtered(self):
        repo = InMemoryAttendanceRepository()
        s1 = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        s1.pull_events()
        s2 = SessionAttendance.create(
            lesson_id="l2", group_id="g2",
            date=datetime(2026, 8, 2, tzinfo=timezone.utc),
            student_ids=["s2"],
        )
        s2.pull_events()
        s1.publish(published_by="admin")
        s1.pull_events()
        repo.add(s1)
        repo.add(s2)
        handler = ListAttendanceByStatusHandler(repo)

        result = handler.handle(
            ListAttendanceByStatusQuery(status="PUBLISHED")
        )

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == s1.id


class TestListStudentAttendanceHistoryHandler:
    def test_returns_filtered(self):
        repo = InMemoryAttendanceRepository()
        s1 = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1", "s2"],
        )
        s1.pull_events()
        s2 = SessionAttendance.create(
            lesson_id="l2", group_id="g2",
            date=datetime(2026, 8, 2, tzinfo=timezone.utc),
            student_ids=["s3"],
        )
        s2.pull_events()
        repo.add(s1)
        repo.add(s2)
        handler = ListStudentAttendanceHistoryHandler(repo)

        result = handler.handle(
            ListStudentAttendanceHistoryQuery(student_id="s1")
        )

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == s1.id
