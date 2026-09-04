"""BCMP-002 — application-layer extension tests (ADR-029 §6).

Covers the three ratified commands (AssignGroup/Pause/Resume), the
open-enrollment invariant (BR-ENR-06, 409 semantics), and that new commands
publish the ratified events.
"""

from __future__ import annotations

from app.application.enrollment.commands import (
    AssignGroupEnrollmentCommand,
    CreateEnrollmentCommand,
    FailEnrollmentCommand,
    PauseEnrollmentCommand,
    PromoteEnrollmentCommand,
    ResumeEnrollmentCommand,
    TransferEnrollmentCommand,
)
from app.application.enrollment.handlers import (
    AssignGroupEnrollmentHandler,
    CreateEnrollmentHandler,
    FailEnrollmentHandler,
    PauseEnrollmentHandler,
    PromoteEnrollmentHandler,
    ResumeEnrollmentHandler,
    TransferEnrollmentCommandHandler,
)
from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.events.enrollment_failed import EnrollmentFailed
from app.domains.enrollment.events.enrollment_promoted import EnrollmentPromoted
from app.domains.enrollment.events.enrollment_transferred import (
    EnrollmentTransferred,
)
from app.domains.shared.identifier import EnrollmentId
from tests.application.enrollment.test_enrollment_application import (
    _NoopValidator,
    FakeEventPublisher,
    FakeUnitOfWork,
    InMemoryEnrollmentRepository,
)


def _enrollment(**overrides) -> Enrollment:
    kwargs = {
        "student_id": "s1",
        "subject_id": "subj-1",
        "program_id": "prog-1",
        "level_id": "lvl-1",
        "level_code": "LVL-1",
        "tenant_id": "tenant-1",
        "group_id": "g1",
    }
    kwargs.update(overrides)
    return Enrollment.create(**kwargs)


class TestAssignGroupEnrollmentHandler:
    def test_assigns_group_stay_active(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = _enrollment()
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AssignGroupEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            AssignGroupEnrollmentCommand(enrollment_id=enrollment.id, group_id="g2")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.group_id == "g2"
        assert dto.status == "ACTIVE"
        assert uow.committed
        assert len(publisher.published_events) == 1

    def test_not_found(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AssignGroupEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            AssignGroupEnrollmentCommand(enrollment_id=EnrollmentId("nope"), group_id="g2")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestPauseEnrollmentHandler:
    def test_pauses_active(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = _enrollment()
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PauseEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(PauseEnrollmentCommand(enrollment_id=enrollment.id))

        assert result.is_success
        assert result.unwrap().status == "PAUSED"
        assert len(publisher.published_events) == 1

    def test_rejects_pending(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = _enrollment()
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PauseEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(PauseEnrollmentCommand(enrollment_id=enrollment.id))

        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


class TestResumeEnrollmentHandler:
    def test_resumes_paused(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = _enrollment()
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.pause()
        enrollment.pull_events()
        repo.add(enrollment)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ResumeEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(ResumeEnrollmentCommand(enrollment_id=enrollment.id))

        assert result.is_success
        assert result.unwrap().status == "ACTIVE"
        assert len(publisher.published_events) == 1

    def test_not_found(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ResumeEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(ResumeEnrollmentCommand(enrollment_id=EnrollmentId("nope")))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestTerminalHandlersNoReEnrollment:
    """BCMP-002A F-2 — Promote/Transfer/Fail are terminal-only per ADR-029
    §7.2: no automatic re-enrollment row is created (corrected after
    BCMP-002R; the aggregate ends in the terminal state)."""

    def _active_enrollment(self, repo):
        enrollment = _enrollment()
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        repo.add(enrollment)
        return enrollment

    def test_promote_is_terminal_and_creates_no_new_enrollment(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = self._active_enrollment(repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = PromoteEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            PromoteEnrollmentCommand(
                enrollment_id=enrollment.id,
                next_level_code="L2",
                next_level_name="Level Two",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == str(enrollment.id)
        assert dto.status == "PROMOTED"
        assert len(repo.list_all()) == 1  # no re-enrollment row
        assert len(publisher.published_events) == 1
        assert isinstance(publisher.published_events[0], EnrollmentPromoted)
        assert publisher.published_events[0].next_level_code == "L2"

    def test_transfer_is_terminal_and_creates_no_new_enrollment(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = self._active_enrollment(repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = TransferEnrollmentCommandHandler(repo, uow, publisher)

        result = handler.handle(
            TransferEnrollmentCommand(enrollment_id=enrollment.id, new_group_id="g2")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "TRANSFERRED"
        assert len(repo.list_all()) == 1
        assert len(publisher.published_events) == 1
        assert isinstance(publisher.published_events[0], EnrollmentTransferred)
        assert publisher.published_events[0].new_group_id == "g2"

    def test_fail_is_terminal_and_creates_no_new_enrollment(self):
        repo = InMemoryEnrollmentRepository()
        enrollment = self._active_enrollment(repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = FailEnrollmentHandler(repo, uow, publisher)

        result = handler.handle(
            FailEnrollmentCommand(enrollment_id=enrollment.id, reason="academic")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "FAILED"
        assert len(repo.list_all()) == 1
        assert len(publisher.published_events) == 1
        assert isinstance(publisher.published_events[0], EnrollmentFailed)


class TestOpenEnrollmentInvariant:
    """ADR-029 §6.5 / BR-ENR-06 — one open enrollment per student+subject."""

    def test_duplicate_open_rejected(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateEnrollmentHandler(repo, uow, publisher, _NoopValidator())

        first = handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                level_code="LVL-1", tenant_id="tenant-1",
            )
        )
        assert first.is_success

        second = handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                level_code="LVL-1", tenant_id="tenant-1",
            )
        )
        assert second.is_failure
        assert second.error_or_none().code == "CONFLICT"

    def test_terminal_enrollment_does_not_block(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateEnrollmentHandler(repo, uow, publisher, _NoopValidator())

        first = handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                level_code="LVL-1", tenant_id="tenant-1", group_id="g1",
            )
        )
        enrollment = repo.get_by_id(EnrollmentId(first.unwrap().id))
        enrollment.activate()
        enrollment.pull_events()
        enrollment.complete()
        enrollment.pull_events()
        repo.update(enrollment)
        uow.committed = False
        second = handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                level_code="LVL-1", tenant_id="tenant-1",
            )
        )
        assert second.is_success

    def test_different_subject_allowed(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateEnrollmentHandler(repo, uow, publisher, _NoopValidator())

        first = handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                level_code="LVL-1", tenant_id="tenant-1",
            )
        )
        assert first.is_success

        second = handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", subject_id="subj-2",
                program_id="prog-1", level_id="lvl-1",
                level_code="LVL-1", tenant_id="tenant-1",
            )
        )
        assert second.is_success

    def test_different_tenant_allowed(self):
        repo = InMemoryEnrollmentRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateEnrollmentHandler(repo, uow, publisher, _NoopValidator())

        first = handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                level_code="LVL-1", tenant_id="tenant-1",
            )
        )
        assert first.is_success

        second = handler.handle(
            CreateEnrollmentCommand(
                student_id="s1", subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                level_code="LVL-1", tenant_id="tenant-2",
            )
        )
        assert second.is_success
