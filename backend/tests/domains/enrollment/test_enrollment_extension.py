"""BCMP-002 (Enrollment BC) — ADR-029 domain extension tests.

Covers the ratified catalog: 3 initial states (ADR-029 §6.3), group-optional
create + activate guard (BR-ENR-03), assign-group with history (BR-ENR-05),
pause/resume (BR-ENR-04), the 11-state lifecycle with 19 transitions
(ADR-029 §7.2), and aggregate-owned GroupAssignment records (§6.6).
"""

from __future__ import annotations

import pytest

from app.domains.enrollment import events as enrollment_events
from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.events.enrollment_created import EnrollmentCreated
from app.domains.enrollment.events.enrollment_paused import EnrollmentPaused
from app.domains.enrollment.events.enrollment_resumed import EnrollmentResumed
from app.domains.enrollment.events.group_changed import GroupChanged
from app.domains.enrollment.exceptions import InvalidEnrollmentStateError
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus


class TestEventPackageExports:
    """BCMP-002A F-5 — every public event is exported from the package."""

    def test_all_twelve_events_exported(self):
        expected = {
            "EnrollmentCreated",
            "EnrollmentActivated",
            "EnrollmentCancelled",
            "EnrollmentCompleted",
            "EnrollmentFailed",
            "EnrollmentPromoted",
            "EnrollmentPaused",
            "EnrollmentResumed",
            "EnrollmentTransferred",
            "EnrollmentWithdrawn",
            "GroupChanged",
            "StudyContractRequested",
        }
        assert set(enrollment_events.__all__) == expected
        for name in expected:
            assert getattr(enrollment_events, name) is not None


def _create(
    student_id: str = "s1",
    subject_id: str = "subj-1",
    group_id: str | None = "g1",
    initial_status: str = EnrollmentStatus.PENDING,
) -> Enrollment:
    return Enrollment.create(
        student_id=student_id,
        subject_id=subject_id,
        program_id="prog-1",
        level_id="lvl-1",
        level_code="LVL-1",
        tenant_id="tenant-1",
        group_id=group_id,
        initial_status=initial_status,
    )


class TestInitialStates:
    def test_ratified_initial_states_are_exactly_three(self):
        assert EnrollmentStatus.INITIAL_STATES == frozenset(
            {"PENDING", "WAITING_PLACEMENT", "WAITING_PAYMENT"}
        )

    @pytest.mark.parametrize(
        "status", ["PENDING", "WAITING_PLACEMENT", "WAITING_PAYMENT"]
    )
    def test_create_accepts_ratified_initial_states(self, status):
        enrollment = _create(initial_status=status)
        assert enrollment.status == status

    def test_create_rejects_active_as_initial(self):
        with pytest.raises(InvalidEnrollmentStateError):
            _create(initial_status=EnrollmentStatus.ACTIVE)

    def test_create_rejects_terminal_as_initial(self):
        with pytest.raises(InvalidEnrollmentStateError):
            _create(initial_status=EnrollmentStatus.COMPLETED)

    def test_create_emits_created_event_with_refs(self):
        enrollment = _create()
        events = enrollment.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, EnrollmentCreated)
        assert event.subject_id == "subj-1"
        assert event.program_id == "prog-1"
        assert event.level_id == "lvl-1"
        assert event.tenant_id == "tenant-1"


class TestGroupOptionalCreate:
    def test_create_without_group(self):
        enrollment = _create(group_id=None)
        assert enrollment.group_id is None
        assert enrollment.group_assignments == []
        assert enrollment.status == EnrollmentStatus.PENDING

    def test_create_with_group_creates_assignment_record(self):
        enrollment = _create(group_id="g1")
        assert len(enrollment.group_assignments) == 1
        assignment = enrollment.group_assignments[0]
        assert assignment.group_id == "g1"
        assert assignment.is_active
        assert assignment.ended_at is None

    def test_activate_requires_group(self):
        enrollment = _create(group_id=None)
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError, match="group must be assigned"):
            enrollment.activate()
        assert enrollment.status == EnrollmentStatus.PENDING


class TestAssignGroup:
    def test_assign_group_from_pending(self):
        enrollment = _create(group_id=None)
        enrollment.pull_events()
        enrollment.assign_group("g9")
        assert enrollment.group_id == "g9"
        assert enrollment.status == EnrollmentStatus.PENDING
        assert len(enrollment.group_assignments) == 1

    def test_assign_group_appends_history_and_closes_previous(self):
        enrollment = _create(group_id="g1")
        enrollment.pull_events()
        enrollment.assign_group("g2")
        assert len(enrollment.group_assignments) == 2
        first, second = enrollment.group_assignments
        assert first.group_id == "g1"
        assert first.ended_at is not None
        assert not first.is_active
        assert second.group_id == "g2"
        assert second.is_active
        assert enrollment.group_id == "g2"

    def test_assign_group_emits_group_changed(self):
        enrollment = _create(group_id="g1")
        enrollment.pull_events()
        enrollment.assign_group("g2")
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], GroupChanged)
        assert events[0].previous_group_id == "g1"
        assert events[0].new_group_id == "g2"

    def test_assign_group_increments_version(self):
        enrollment = _create(group_id="g1")
        enrollment.pull_events()
        assert enrollment.version == 1
        enrollment.assign_group("g2")
        assert enrollment.version == 2

    def test_assign_same_group_rejected(self):
        enrollment = _create(group_id="g1")
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError, match="already assigned"):
            enrollment.assign_group("g1")

    def test_assign_group_from_active_is_stay_active(self):
        enrollment = _create(group_id="g1")
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.assign_group("g2")
        assert enrollment.status == EnrollmentStatus.ACTIVE

    def test_assign_group_from_terminal_rejected(self):
        enrollment = _create(group_id="g1")
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.complete()
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.assign_group("g2")


class TestPauseResume:
    def test_pause_requires_active(self):
        enrollment = _create()
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.pause()

    def test_pause_transitions_to_paused(self):
        enrollment = _create()
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.pause()
        assert enrollment.status == EnrollmentStatus.PAUSED
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentPaused)
        # ADR-029 §7.3 — new events carry tenant_id (ambient context).
        assert events[0].tenant_id == "tenant-1"

    def test_resume_requires_paused(self):
        enrollment = _create()
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.resume()

    def test_resume_transitions_to_active(self):
        enrollment = _create()
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.pause()
        enrollment.pull_events()
        enrollment.resume()
        assert enrollment.status == EnrollmentStatus.ACTIVE
        events = enrollment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], EnrollmentResumed)
        # ADR-029 §7.3 — new events carry tenant_id (ambient context).
        assert events[0].tenant_id == "tenant-1"

    def test_complete_from_paused(self):
        enrollment = _create()
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.pause()
        enrollment.pull_events()
        enrollment.complete()
        assert enrollment.status == EnrollmentStatus.COMPLETED

    def test_withdraw_from_paused(self):
        enrollment = _create()
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.pause()
        enrollment.pull_events()
        enrollment.withdraw(reason="left")
        assert enrollment.status == EnrollmentStatus.WITHDRAWN

    def test_cancel_from_paused(self):
        enrollment = _create()
        enrollment.pull_events()
        enrollment.activate()
        enrollment.pull_events()
        enrollment.pause()
        enrollment.pull_events()
        enrollment.cancel()
        assert enrollment.status == EnrollmentStatus.CANCELLED


class TestTransitionTable:
    """ADR-029 §7.2 — 19 ratified transitions."""

    def test_transition_count(self):
        count = sum(
            len(targets)
            for targets in EnrollmentStatus._valid_transitions.values()
        )
        assert count == 19

    def test_pending_outgoing(self):
        assert EnrollmentStatus.can_transition_to("PENDING", "WAITING_PLACEMENT")
        assert EnrollmentStatus.can_transition_to("PENDING", "WAITING_PAYMENT")
        assert EnrollmentStatus.can_transition_to("PENDING", "ACTIVE")
        assert EnrollmentStatus.can_transition_to("PENDING", "CANCELLED")

    def test_waiting_placement_outgoing(self):
        assert EnrollmentStatus.can_transition_to("WAITING_PLACEMENT", "ACTIVE")
        assert EnrollmentStatus.can_transition_to("WAITING_PLACEMENT", "WAITING_PAYMENT")
        assert EnrollmentStatus.can_transition_to("WAITING_PLACEMENT", "CANCELLED")

    def test_waiting_payment_outgoing(self):
        assert EnrollmentStatus.can_transition_to("WAITING_PAYMENT", "ACTIVE")
        assert EnrollmentStatus.can_transition_to("WAITING_PAYMENT", "CANCELLED")

    def test_active_outgoing(self):
        for target in (
            "PAUSED", "PROMOTED", "TRANSFERRED", "WITHDRAWN", "FAILED", "COMPLETED",
        ):
            assert EnrollmentStatus.can_transition_to("ACTIVE", target), target

    def test_paused_outgoing(self):
        assert EnrollmentStatus.can_transition_to("PAUSED", "ACTIVE")
        assert EnrollmentStatus.can_transition_to("PAUSED", "COMPLETED")
        assert EnrollmentStatus.can_transition_to("PAUSED", "WITHDRAWN")
        assert EnrollmentStatus.can_transition_to("PAUSED", "CANCELLED")

    def test_forbidden_transitions(self):
        assert not EnrollmentStatus.can_transition_to("PENDING", "PAUSED")
        assert not EnrollmentStatus.can_transition_to("WAITING_PAYMENT", "PAUSED")
        assert not EnrollmentStatus.can_transition_to("PAUSED", "PROMOTED")
        assert not EnrollmentStatus.can_transition_to("PAUSED", "TRANSFERRED")
        assert not EnrollmentStatus.can_transition_to("WAITING_PLACEMENT", "COMPLETED")
        assert not EnrollmentStatus.can_transition_to("COMPLETED", "ACTIVE")

    def test_waiting_placement_activate_requires_group(self):
        enrollment = _create(group_id=None, initial_status="WAITING_PLACEMENT")
        enrollment.pull_events()
        with pytest.raises(InvalidEnrollmentStateError):
            enrollment.activate()
        enrollment.assign_group("g1")
        enrollment.activate()
        assert enrollment.status == EnrollmentStatus.ACTIVE
