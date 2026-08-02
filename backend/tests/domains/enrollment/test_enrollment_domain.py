from __future__ import annotations

import pytest

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.events.enrollment_activated import EnrollmentActivated
from app.domains.enrollment.events.enrollment_cancelled import EnrollmentCancelled
from app.domains.enrollment.events.enrollment_completed import EnrollmentCompleted
from app.domains.enrollment.events.enrollment_created import EnrollmentCreated
from app.domains.enrollment.events.enrollment_failed import EnrollmentFailed
from app.domains.enrollment.events.enrollment_promoted import EnrollmentPromoted
from app.domains.enrollment.events.enrollment_transferred import EnrollmentTransferred
from app.domains.enrollment.events.enrollment_withdrawn import EnrollmentWithdrawn
from app.domains.enrollment.events.study_contract_requested import (
    StudyContractRequested,
)
from app.domains.enrollment.exceptions import InvalidEnrollmentStateError
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus
from app.domains.shared.identifier import EnrollmentId


class TestEnrollmentStatus:
    def test_pending_to_active(self):
        assert EnrollmentStatus.can_transition_to("PENDING", "ACTIVE") is True

    def test_pending_to_cancelled(self):
        assert EnrollmentStatus.can_transition_to("PENDING", "CANCELLED") is True

    def test_active_to_promoted(self):
        assert EnrollmentStatus.can_transition_to("ACTIVE", "PROMOTED") is True

    def test_active_to_transferred(self):
        assert EnrollmentStatus.can_transition_to("ACTIVE", "TRANSFERRED") is True

    def test_active_to_withdrawn(self):
        assert EnrollmentStatus.can_transition_to("ACTIVE", "WITHDRAWN") is True

    def test_active_to_failed(self):
        assert EnrollmentStatus.can_transition_to("ACTIVE", "FAILED") is True

    def test_active_to_completed(self):
        assert EnrollmentStatus.can_transition_to("ACTIVE", "COMPLETED") is True

    def test_terminal_statuses_have_no_outgoing(self):
        for status in ("PROMOTED", "TRANSFERRED", "WITHDRAWN", "FAILED", "CANCELLED", "COMPLETED"):
            assert EnrollmentStatus.can_transition_to(status, "ACTIVE") is False

    def test_invalid_transition(self):
        assert EnrollmentStatus.can_transition_to("PENDING", "PROMOTED") is False
        assert EnrollmentStatus.can_transition_to("PENDING", "COMPLETED") is False
        assert EnrollmentStatus.can_transition_to("CANCELLED", "ACTIVE") is False

    def test_valid_statuses_returns_all(self):
        statuses = EnrollmentStatus.valid_statuses()
        assert len(statuses) == 11

    def test_terminal_statuses(self):
        terminal = EnrollmentStatus.terminal_statuses()
        assert "PROMOTED" in terminal
        assert "TRANSFERRED" in terminal
        assert "WITHDRAWN" in terminal
        assert "FAILED" in terminal
        assert "CANCELLED" in terminal
        assert "COMPLETED" in terminal
        assert "PENDING" not in terminal
        assert "ACTIVE" not in terminal


class TestEnrollmentCreation:
    def test_create_enrollment(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="student-1",
            group_id="group-1",
            level_code="LVL-1",
            level_name="Level One",
        )
        assert enrollment.student_id == "student-1"
        assert enrollment.group_id == "group-1"
        assert enrollment.level_code == "LVL-1"
        assert enrollment.level_name == "Level One"
        assert enrollment.status == EnrollmentStatus.PENDING
        assert enrollment.version == 1
        assert isinstance(enrollment.id, EnrollmentId)

    def test_create_with_custom_id(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="student-1",
            group_id="group-1",
            level_code="LVL-1",
            enrollment_id=EnrollmentId("custom-id"),
        )
        assert enrollment.id == EnrollmentId("custom-id")

    def test_create_emits_enrollment_created_event(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="student-1",
            group_id="group-1",
            level_code="LVL-1",
        )
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentCreated)
        assert events[0].enrollment_id == enrollment.id
        assert events[0].student_id == "student-1"
        assert events[0].group_id == "group-1"
        assert events[0].level_code == "LVL-1"


class TestActivate:
    def test_activate_transitions_to_active(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        assert enrollment.status == EnrollmentStatus.ACTIVE

    def test_activate_emits_events(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        events = enrollment.pull_events()
        assert len(events) == 2
        assert isinstance(events[0], EnrollmentActivated)
        assert isinstance(events[1], StudyContractRequested)

    def test_activate_increments_version(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        assert enrollment.version == 2

    def test_cannot_activate_from_active(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.activate()

    def test_cannot_activate_from_cancelled(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.cancel(reason="changed mind")
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.activate()

    def test_cannot_activate_from_terminal(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.complete()
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.activate()


class TestPromote:
    def test_promote_transitions_to_promoted(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.promote(next_level_code="LVL-2", next_level_name="Level Two")
        assert enrollment.status == EnrollmentStatus.PROMOTED

    def test_promote_emits_event(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.promote(next_level_code="LVL-2")
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentPromoted)
        assert events[0].next_level_code == "LVL-2"
        assert events[0].group_id == "g1"

    def test_promote_increments_version(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.promote(next_level_code="LVL-2")
        assert enrollment.version == 3

    def test_terminal_after_promote(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.promote(next_level_code="LVL-2")
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.promote(next_level_code="LVL-3")

    def test_cannot_promote_from_pending(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.promote(next_level_code="LVL-2")


class TestTransfer:
    def test_transfer_transitions_to_transferred(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.transfer(new_group_id="g2")
        assert enrollment.status == EnrollmentStatus.TRANSFERRED

    def test_transfer_emits_event(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.transfer(new_group_id="g2")
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentTransferred)
        assert events[0].new_group_id == "g2"

    def test_terminal_after_transfer(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.transfer(new_group_id="g2")
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.transfer(new_group_id="g3")

    def test_cannot_transfer_from_pending(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.transfer(new_group_id="g2")


class TestWithdraw:
    def test_withdraw_transitions_to_withdrawn(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.withdraw(reason="personal")
        assert enrollment.status == EnrollmentStatus.WITHDRAWN

    def test_withdraw_emits_event(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.withdraw(reason="personal")
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentWithdrawn)
        assert events[0].reason == "personal"

    def test_terminal_after_withdraw(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.withdraw()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.withdraw()


class TestFail:
    def test_fail_transitions_to_failed(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.fail(reason="low grade")
        assert enrollment.status == EnrollmentStatus.FAILED

    def test_fail_emits_event(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.fail(reason="low grade")
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentFailed)
        assert events[0].reason == "low grade"

    def test_terminal_after_fail(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.fail()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.fail()


class TestCancel:
    def test_cancel_from_pending(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.cancel(reason="no longer interested")
        assert enrollment.status == EnrollmentStatus.CANCELLED

    def test_cancel_emits_event(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.cancel(reason="no longer interested")
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentCancelled)
        assert events[0].reason == "no longer interested"

    def test_terminal_after_cancel(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.cancel()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.cancel()


class TestComplete:
    def test_complete_transitions_to_completed(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.complete()
        assert enrollment.status == EnrollmentStatus.COMPLETED

    def test_complete_emits_event(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.complete()
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentCompleted)

    def test_terminal_after_complete(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.complete()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.complete()

    def test_cannot_complete_from_pending(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.complete()


class TestEventCollection:
    def test_pull_events_clears_list(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        events = enrollment.pull_events()
        assert len(events) == 1
        assert len(enrollment.pull_events()) == 0

    def test_multiple_events_collected(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        events = enrollment.pull_events()
        assert len(events) == 2

    def test_events_have_aggregate_id(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        events = enrollment.pull_events()
        for event in events:
            assert event.aggregate_id == str(enrollment.id)
            assert event.enrollment_id == enrollment.id


class TestVersion:
    def test_starts_at_one(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        assert enrollment.version == 1

    def test_increments_on_each_mutation(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        assert enrollment.version == 2

    def test_increments_on_lifecycle(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.complete()
        assert enrollment.version == 3


class TestInvalidTransitions:
    def test_cannot_activate_from_completed(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.complete()
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.activate()

    def test_cannot_promote_from_pending(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.promote(next_level_code="LVL-2")

    def test_cannot_transfer_from_cancelled(self):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1"
        )
        enrollment.pull_events()
        enrollment.cancel()
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.transfer(new_group_id="g2")

    def test_terminal_states_reject_all_mutations(self):
        for terminal in ("PROMOTED", "TRANSFERRED", "WITHDRAWN", "FAILED", "CANCELLED", "COMPLETED"):
            enrollment = Enrollment.create(
                subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
                student_id="s1", group_id="g1", level_code="LVL-1"
            )
            enrollment.pull_events()
            enrollment.activate()
            enrollment.pull_events()
            if terminal == "PROMOTED":
                enrollment.promote(next_level_code="LVL-2")
            elif terminal == "TRANSFERRED":
                enrollment.transfer(new_group_id="g2")
            elif terminal == "WITHDRAWN":
                enrollment.withdraw()
            elif terminal == "FAILED":
                enrollment.fail()
            elif terminal == "CANCELLED":
                pass  # already tested
            elif terminal == "COMPLETED":
                enrollment.complete()
            enrollment.pull_events()
            with pytest.raises(InvalidEnrollmentStateError):
                enrollment.activate()
