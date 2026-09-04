from __future__ import annotations

from app.application.enrollment.commands import (
    ActivateEnrollmentCommand,
    CancelEnrollmentCommand,
    CompleteEnrollmentCommand,
    CreateEnrollmentCommand,
    FailEnrollmentCommand,
    PromoteEnrollmentCommand,
    TransferEnrollmentCommand,
    WithdrawEnrollmentCommand,
)
from app.application.enrollment.handlers import (
    ActivateEnrollmentHandler,
    CancelEnrollmentHandler,
    CompleteEnrollmentHandler,
    CreateEnrollmentHandler,
    FailEnrollmentHandler,
    GetEnrollmentByIdHandler,
    ListEnrollmentsByStatusHandler,
    ListEnrollmentsByStudentHandler,
    ListEnrollmentsHandler,
    PromoteEnrollmentHandler,
    TransferEnrollmentHandler,
    WithdrawEnrollmentHandler,
)
from app.application.enrollment.queries import (
    GetEnrollmentByIdQuery,
    ListEnrollmentsByStatusQuery,
    ListEnrollmentsByStudentQuery,
    ListEnrollmentsQuery,
)
from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.repositories import EnrollmentRepository
from app.domains.shared.identifier import EnrollmentId


class InMemoryEnrollmentRepository(EnrollmentRepository):
    def __init__(self) -> None:
        self._store: dict[EnrollmentId, Enrollment] = {}

    def next_id(self) -> EnrollmentId:
        return EnrollmentId("test-id")

    def add(self, enrollment: Enrollment) -> None:
        self._store[enrollment.id] = enrollment

    def get_by_id(self, enrollment_id: EnrollmentId) -> Enrollment | None:
        return self._store.get(enrollment_id)

    def exists_by_id(self, id: EnrollmentId) -> bool:
        return id in self._store

    def update(self, enrollment: Enrollment) -> None:
        self._store[enrollment.id] = enrollment

    def list_all(self) -> list[Enrollment]:
        return list(self._store.values())

    def list_by_status(self, status: str) -> list[Enrollment]:
        return [e for e in self._store.values() if e.status == status]

    def list_by_student(self, student_id: str) -> list[Enrollment]:
        return [e for e in self._store.values() if e.student_id == student_id]

    def list_by_group(self, group_id: str) -> list[Enrollment]:
        return [e for e in self._store.values() if e.group_id == group_id]

    def list_assignments(self, enrollment_id: EnrollmentId) -> list:

        return [a for e in self._store.values() if e.id == enrollment_id
                for a in e.group_assignments]

    def has_open_for_student_subject(
        self, tenant_id: str, student_id: str, subject_id: str
    ) -> bool:
        from app.domains.enrollment.value_objects.enrollment_status import (
            EnrollmentStatus,
        )

        return any(
            e.student_id == student_id
            and e.subject_id == subject_id
            and e.tenant_id == tenant_id
            and e.status not in EnrollmentStatus.terminal_statuses()
            for e in self._store.values()
        )

    def get(self, object_id: str) -> Enrollment | None:
        eid = EnrollmentId(object_id) if not isinstance(object_id, EnrollmentId) else object_id
        return self.get_by_id(eid)

    def remove(self, enrollment: Enrollment) -> None:
        self._store.pop(enrollment.id, None)

    def exists(self, **filters: object) -> bool:
        for e in self._store.values():
            match = True
            for col, val in filters.items():
                if getattr(e, col, None) != val:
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


class _NoopValidator:
    """ACADEMIC-01 — the reference validator is exercised end-to-end in the
    API integrity tests; unit-level orchestration tests pass a no-op."""

    def validate(self, **_kwargs):
        return None


class TestCreateEnrollmentHandler:
    def test_creates_enrollment(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateEnrollmentHandler(repo, uow, publisher, _NoopValidator())

        result = handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", group_id="g1", level_code="LVL-1",
                level_name="Level One",
                subject_id="subj-1", program_id="prog-1", level_id="lvl-1",
                tenant_id="tenant-1",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.student_id == "s1"
        assert dto.group_id == "g1"
        assert dto.level_code == "LVL-1"
        assert dto.level_name == "Level One"
        assert dto.status == "PENDING"
        assert dto.version == 1
        assert uow.committed

    def test_publishes_events(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateEnrollmentHandler(repo, uow, publisher, _NoopValidator())

        handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", group_id="g1", level_code="LVL-1",
                subject_id="subj-1", program_id="prog-1", level_id="lvl-1",
                tenant_id="tenant-1",
            )
        )

        assert len(publisher.published_events) == 1


class TestActivateEnrollmentHandler:
    def test_activates_enrollment(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ActivateEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(ActivateEnrollmentCommand(enrollment_id=enrollment.id))

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "ACTIVE"

    def test_not_found(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ActivateEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(ActivateEnrollmentCommand(enrollment_id=EnrollmentId("not-found")))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_from_terminal(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.complete()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ActivateEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(ActivateEnrollmentCommand(enrollment_id=enrollment.id))

        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


class TestPromoteEnrollmentHandler:
    def test_promotes_and_creates_new(self):
        """ADR-029 §7.2 — promote is terminal; no re-enrollment row (BCMP-002A)."""
        repo = InMemoryEnrollmentRepository()
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PromoteEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            PromoteEnrollmentCommand(
                enrollment_id=enrollment.id,
                next_level_code="LVL-2",
                next_level_name="Level Two",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == str(enrollment.id)
        assert dto.status == "PROMOTED"
        assert len(list(repo.list_all())) == 1
        assert len(publisher.published_events) == 1

    def test_not_found(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PromoteEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            PromoteEnrollmentCommand(
                enrollment_id=EnrollmentId("not-found"), next_level_code="LVL-2"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestTransferEnrollmentHandler:
    def test_transfers_and_creates_new(self):
        """ADR-029 §7.2 — transfer is terminal; no re-enrollment row (BCMP-002A)."""
        repo = InMemoryEnrollmentRepository()
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = TransferEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            TransferEnrollmentCommand(
                enrollment_id=enrollment.id, new_group_id="g2"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == str(enrollment.id)
        assert dto.status == "TRANSFERRED"
        assert len(list(repo.list_all())) == 1
        assert len(publisher.published_events) == 1

    def test_not_found(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = TransferEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            TransferEnrollmentCommand(
                enrollment_id=EnrollmentId("not-found"), new_group_id="g2"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestWithdrawEnrollmentHandler:
    def test_withdraws(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = WithdrawEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            WithdrawEnrollmentCommand(
                enrollment_id=enrollment.id, reason="personal"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "WITHDRAWN"

    def test_not_found(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = WithdrawEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            WithdrawEnrollmentCommand(enrollment_id=EnrollmentId("not-found"))
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestFailEnrollmentHandler:
    def test_fails_and_creates_new(self):
        """ADR-029 §7.2 — fail is terminal; no re-enrollment row (BCMP-002A)."""
        repo = InMemoryEnrollmentRepository()
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = FailEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            FailEnrollmentCommand(enrollment_id=enrollment.id, reason="low grade")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == str(enrollment.id)
        assert dto.status == "FAILED"
        assert len(list(repo.list_all())) == 1
        assert len(publisher.published_events) == 1

    def test_not_found(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = FailEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            FailEnrollmentCommand(enrollment_id=EnrollmentId("not-found"))
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestCancelEnrollmentHandler:
    def test_cancels(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CancelEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            CancelEnrollmentCommand(enrollment_id=enrollment.id, reason="cancelled")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "CANCELLED"

    def test_not_found(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CancelEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            CancelEnrollmentCommand(enrollment_id=EnrollmentId("not-found"))
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestCompleteEnrollmentHandler:
    def test_completes(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CompleteEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            CompleteEnrollmentCommand(enrollment_id=enrollment.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "COMPLETED"

    def test_not_found(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CompleteEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            CompleteEnrollmentCommand(enrollment_id=EnrollmentId("not-found"))
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestGetEnrollmentByIdHandler:
    def test_returns_enrollment(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        repo.add(enrollment)
        handler = GetEnrollmentByIdHandler(repo)

        result = handler.handle(GetEnrollmentByIdQuery(enrollment_id=enrollment.id))

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == str(enrollment.id)
        assert dto.student_id == "s1"

    def test_returns_failure_when_not_found(self):
        repo = InMemoryEnrollmentRepository()
        handler = GetEnrollmentByIdHandler(repo)

        result = handler.handle(GetEnrollmentByIdQuery(enrollment_id=EnrollmentId("not-found")))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestListEnrollmentsHandler:
    def test_returns_all(self):
        repo = InMemoryEnrollmentRepository()
        e1 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g1", level_code="LVL-1")
        e1.pull_events()
        e2 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s2", group_id="g2", level_code="LVL-1")
        e2.pull_events()
        repo.add(e1)
        repo.add(e2)
        handler = ListEnrollmentsHandler(repo)

        result = handler.handle(ListEnrollmentsQuery())

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 2

    def test_returns_empty(self):
        repo = InMemoryEnrollmentRepository()
        handler = ListEnrollmentsHandler(repo)

        result = handler.handle(ListEnrollmentsQuery())

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 0


class TestListEnrollmentsByStatusHandler:
    def test_returns_filtered(self):
        repo = InMemoryEnrollmentRepository()
        e1 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g1", level_code="LVL-1")
        e1.pull_events()
        e2 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s2", group_id="g2", level_code="LVL-1")
        e2.pull_events()
        e1.activate()
        e1.pull_events()
        repo.add(e1)
        repo.add(e2)
        handler = ListEnrollmentsByStatusHandler(repo)

        result = handler.handle(ListEnrollmentsByStatusQuery(status="ACTIVE"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 1
        assert dtos[0].id == str(e1.id)

    def test_returns_empty_when_none(self):
        repo = InMemoryEnrollmentRepository()
        handler = ListEnrollmentsByStatusHandler(repo)

        result = handler.handle(ListEnrollmentsByStatusQuery(status="ACTIVE"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 0


class TestListEnrollmentsByStudentHandler:
    def test_returns_filtered(self):
        repo = InMemoryEnrollmentRepository()
        e1 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g1", level_code="LVL-1")
        e1.pull_events()
        e2 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s2", group_id="g2", level_code="LVL-1")
        e2.pull_events()
        e3 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g3", level_code="LVL-2")
        e3.pull_events()
        repo.add(e1)
        repo.add(e2)
        repo.add(e3)
        handler = ListEnrollmentsByStudentHandler(repo)

        result = handler.handle(ListEnrollmentsByStudentQuery(student_id="s1"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 2
        assert all(d.student_id == "s1" for d in dtos)

    def test_returns_empty_when_none(self):
        repo = InMemoryEnrollmentRepository()
        handler = ListEnrollmentsByStudentHandler(repo)

        result = handler.handle(ListEnrollmentsByStudentQuery(student_id="s1"))

        assert result.is_success
        dtos = result.unwrap()
        assert len(dtos) == 0
