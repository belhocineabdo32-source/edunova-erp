from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest

from app.domains.group.entities.capacity_history_entry import CapacityHistoryEntry
from app.domains.group.entities.group import Group
from app.domains.group.entities.schedule_assignment import ScheduleAssignment
from app.domains.group.entities.teacher_assignment import TeacherAssignment
from app.domains.group.entities.tuition_history_entry import TuitionHistoryEntry
from app.domains.group.events.capacity_adjusted import CapacityAdjusted
from app.domains.group.events.group_activated import GroupActivated
from app.domains.group.events.group_created import GroupCreated
from app.domains.group.events.group_name_edited import GroupNameEdited
from app.domains.group.events.merge_recommended import MergeRecommended
from app.domains.group.events.schedule_assigned import ScheduleAssigned
from app.domains.group.events.teacher_assigned import TeacherAssigned
from app.domains.group.events.tuition_adjusted import TuitionAdjusted
from app.domains.group.exceptions import InvalidGroupStateError
from app.domains.group.value_objects.group_status import GroupStatus

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def group() -> Group:
    return Group.create(
        name="GRP-ENG-L1",
        program_code="ENG",
        program_name="English",
        level_code="L1",
        level_name="Beginner",
        capacity=15,
    )


# ---------------------------------------------------------------------------
# Value Object Tests — GroupStatus
# ---------------------------------------------------------------------------


class TestGroupStatus:
    def test_planned_to_active(self) -> None:
        assert GroupStatus.can_transition_to(GroupStatus.PLANNED, GroupStatus.ACTIVE)

    def test_planned_to_cancelled(self) -> None:
        assert GroupStatus.can_transition_to(GroupStatus.PLANNED, GroupStatus.CANCELLED)

    def test_active_to_inactive(self) -> None:
        assert GroupStatus.can_transition_to(GroupStatus.ACTIVE, GroupStatus.INACTIVE)

    def test_active_to_closed(self) -> None:
        assert GroupStatus.can_transition_to(GroupStatus.ACTIVE, GroupStatus.CLOSED)

    def test_inactive_to_active(self) -> None:
        assert GroupStatus.can_transition_to(GroupStatus.INACTIVE, GroupStatus.ACTIVE)

    def test_inactive_to_closed(self) -> None:
        assert GroupStatus.can_transition_to(GroupStatus.INACTIVE, GroupStatus.CLOSED)

    def test_terminal_states_have_no_outgoing(self) -> None:
        for s in (GroupStatus.CLOSED, GroupStatus.CANCELLED):
            for t in GroupStatus.valid_statuses():
                assert not GroupStatus.can_transition_to(s, t)

    def test_invalid_transition(self) -> None:
        assert not GroupStatus.can_transition_to(GroupStatus.PLANNED, GroupStatus.CLOSED)

    def test_valid_statuses_returns_all(self) -> None:
        all_statuses = GroupStatus.valid_statuses()
        assert GroupStatus.PLANNED in all_statuses
        assert GroupStatus.ACTIVE in all_statuses
        assert GroupStatus.INACTIVE in all_statuses
        assert GroupStatus.CLOSED in all_statuses
        assert GroupStatus.CANCELLED in all_statuses


# ---------------------------------------------------------------------------
# Entity Tests
# ---------------------------------------------------------------------------


class TestTeacherAssignment:
    def test_creates_teacher_assignment(self) -> None:
        ta = TeacherAssignment(
            id=uuid4(),
            teacher_id="T1",
            teacher_name="John Doe",
            from_lesson=1,
        )
        assert ta.teacher_id == "T1"
        assert ta.teacher_name == "John Doe"
        assert ta.from_lesson == 1

    def test_entity_equality(self) -> None:
        tid = uuid4()
        ta1 = TeacherAssignment(id=tid, teacher_id="T1", teacher_name="A")
        ta2 = TeacherAssignment(id=tid, teacher_id="T1", teacher_name="A")
        assert ta1 == ta2


class TestScheduleAssignment:
    def test_creates_schedule_assignment(self) -> None:
        sa = ScheduleAssignment(
            id=uuid4(),
            days=("MON", "WED"),
            time_slot="09:00-10:30",
            room="R101",
        )
        assert sa.days == ("MON", "WED")
        assert sa.time_slot == "09:00-10:30"
        assert sa.room == "R101"


class TestTuitionHistoryEntry:
    def test_creates_entry(self) -> None:
        entry = TuitionHistoryEntry(
            id=uuid4(),
            amount=Decimal(5000),
            currency="DZD",
        )
        assert entry.amount == Decimal(5000)
        assert entry.currency == "DZD"


class TestCapacityHistoryEntry:
    def test_creates_entry(self) -> None:
        entry = CapacityHistoryEntry(
            id=uuid4(),
            capacity=15,
            reason="Initial setup",
        )
        assert entry.capacity == 15
        assert entry.reason == "Initial setup"


# ---------------------------------------------------------------------------
# Group Creation
# ---------------------------------------------------------------------------


class TestGroupCreation:
    def test_create_group(self, group: Group) -> None:
        assert group.name == "GRP-ENG-L1"
        assert group.status == GroupStatus.PLANNED
        assert group.program_code == "ENG"
        assert group.program_name == "English"
        assert group.level_code == "L1"
        assert group.level_name == "Beginner"
        assert group.capacity == 15
        assert group.version == 1

    def test_create_with_custom_id(self) -> None:
        g = Group.create(
            name="GRP-FR-A1",
            program_code="FR",
            program_name="French",
            group_id="custom-id",
        )
        assert g.id == "custom-id"

    def test_create_emits_group_created_event(self, group: Group) -> None:
        events = group.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, GroupCreated)
        assert event.group_id == group.id
        assert event.name == "GRP-ENG-L1"
        assert event.program_code == "ENG"

    def test_create_without_enrollments(self) -> None:
        g = Group.create(name="GRP-TEST", program_code="TEST", program_name="Test")
        assert g.status == GroupStatus.PLANNED
        assert len(g.teacher_assignments) == 0


# ---------------------------------------------------------------------------
# Lifecycle — Activate
# ---------------------------------------------------------------------------


class TestActivate:
    def test_activate_transitions_to_active(self, group: Group) -> None:
        group.activate()
        assert group.status == GroupStatus.ACTIVE

    def test_activate_emits_event(self, group: Group) -> None:
        group.pull_events()
        group.activate()
        events = group.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], GroupActivated)

    def test_activate_increments_version(self, group: Group) -> None:
        group.activate()
        assert group.version == 2

    def test_cannot_activate_from_active(self, group: Group) -> None:
        group.activate()
        with pytest.raises(InvalidGroupStateError):
            group.activate()

    def test_cannot_activate_from_cancelled(self, group: Group) -> None:
        group.cancel()
        with pytest.raises(InvalidGroupStateError):
            group.activate()

    def test_cannot_activate_from_closed(self, group: Group) -> None:
        group.activate()
        group.close()
        with pytest.raises(InvalidGroupStateError):
            group.activate()


# ---------------------------------------------------------------------------
# Lifecycle — Deactivate
# ---------------------------------------------------------------------------


class TestDeactivate:
    def test_deactivate_transitions_to_inactive(self, group: Group) -> None:
        group.activate()
        group.deactivate()
        assert group.status == GroupStatus.INACTIVE

    def test_cannot_deactivate_from_planned(self, group: Group) -> None:
        with pytest.raises(InvalidGroupStateError):
            group.deactivate()

    def test_cannot_deactivate_from_cancelled(self, group: Group) -> None:
        group.cancel()
        with pytest.raises(InvalidGroupStateError):
            group.deactivate()

    def test_inactive_can_reactivate(self, group: Group) -> None:
        group.activate()
        group.deactivate()
        group.activate()
        assert group.status == GroupStatus.ACTIVE


# ---------------------------------------------------------------------------
# Lifecycle — Close
# ---------------------------------------------------------------------------


class TestClose:
    def test_close_from_active(self, group: Group) -> None:
        group.activate()
        group.close(reason="Course completed")
        assert group.status == GroupStatus.CLOSED

    def test_close_from_inactive(self, group: Group) -> None:
        group.activate()
        group.deactivate()
        group.close()
        assert group.status == GroupStatus.CLOSED

    def test_cannot_close_from_planned(self, group: Group) -> None:
        with pytest.raises(InvalidGroupStateError):
            group.close()

    def test_terminal_after_close(self, group: Group) -> None:
        group.activate()
        group.close()
        with pytest.raises(InvalidGroupStateError):
            group.activate()


# ---------------------------------------------------------------------------
# Lifecycle — Cancel
# ---------------------------------------------------------------------------


class TestCancel:
    def test_cancel_from_planned(self, group: Group) -> None:
        group.cancel()
        assert group.status == GroupStatus.CANCELLED

    def test_terminal_after_cancel(self, group: Group) -> None:
        group.cancel()
        with pytest.raises(InvalidGroupStateError):
            group.edit_name("New Name")


# ---------------------------------------------------------------------------
# Name Editing
# ---------------------------------------------------------------------------


class TestEditName:
    def test_edit_name(self, group: Group) -> None:
        group.edit_name("GRP-ENG-L1-v2")
        assert group.name == "GRP-ENG-L1-v2"

    def test_edit_name_emits_event(self, group: Group) -> None:
        group.pull_events()
        group.edit_name("New Name")
        events = group.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], GroupNameEdited)
        assert events[0].old_name == "GRP-ENG-L1"
        assert events[0].new_name == "New Name"

    def test_edit_name_increments_version(self, group: Group) -> None:
        group.edit_name("v2")
        assert group.version == 2

    def test_cannot_edit_name_in_terminal_state(self, group: Group) -> None:
        group.cancel()
        with pytest.raises(InvalidGroupStateError):
            group.edit_name("v2")


# ---------------------------------------------------------------------------
# Teacher Assignment
# ---------------------------------------------------------------------------


class TestAssignTeacher:
    def test_assign_teacher(self, group: Group) -> None:
        ta = group.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        assert len(group.teacher_assignments) == 1
        assert group.teacher_assignments[0].teacher_id == "T1"
        assert ta.teacher_name == "John"

    def test_assign_teacher_emits_event(self, group: Group) -> None:
        group.pull_events()
        group.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        events = group.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], TeacherAssigned)
        assert events[0].teacher_id == "T1"

    def test_assign_teacher_increments_version(self, group: Group) -> None:
        group.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        assert group.version == 2

    def test_cannot_assign_teacher_in_terminal_state(self, group: Group) -> None:
        group.cancel()
        with pytest.raises(InvalidGroupStateError):
            group.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)

    def test_teacher_history_preserved(self, group: Group) -> None:
        group.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        group.assign_teacher(teacher_id="T2", teacher_name="Jane", from_lesson=5)
        assert len(group.teacher_assignments) == 2
        assert group.teacher_assignments[1].teacher_id == "T2"


# ---------------------------------------------------------------------------
# Schedule Assignment
# ---------------------------------------------------------------------------


class TestAssignSchedule:
    def test_assign_schedule(self, group: Group) -> None:
        sa = group.assign_schedule(days=("MON", "WED"), time_slot="09:00", room="R101")
        assert len(group.schedule_assignments) == 1
        assert group.schedule_assignments[0].days == ("MON", "WED")
        assert sa.time_slot == "09:00"

    def test_assign_schedule_emits_event(self, group: Group) -> None:
        group.pull_events()
        group.assign_schedule(days=("MON",), time_slot="09:00", room="R101")
        events = group.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], ScheduleAssigned)
        assert events[0].days == ("MON",)

    def test_assign_schedule_increments_version(self, group: Group) -> None:
        group.assign_schedule(days=("MON",), time_slot="09:00")
        assert group.version == 2

    def test_schedule_history_preserved(self, group: Group) -> None:
        group.assign_schedule(days=("MON",), time_slot="09:00")
        group.assign_schedule(days=("TUE", "THU"), time_slot="11:00")
        assert len(group.schedule_assignments) == 2


# ---------------------------------------------------------------------------
# Tuition History
# ---------------------------------------------------------------------------


class TestAdjustTuition:
    def test_adjust_tuition(self, group: Group) -> None:
        entry = group.adjust_tuition(amount=Decimal(5000), changed_by="Admin")
        assert group.tuition_amount == Decimal(5000)
        assert len(group.tuition_history) == 1
        assert entry.amount == Decimal(5000)

    def test_adjust_tuition_emits_event(self, group: Group) -> None:
        group.pull_events()
        group.adjust_tuition(amount=Decimal(5000), changed_by="Admin")
        events = group.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], TuitionAdjusted)
        assert events[0].amount == Decimal(5000)

    def test_adjust_tuition_increments_version(self, group: Group) -> None:
        group.adjust_tuition(amount=Decimal(5000))
        assert group.version == 2

    def test_tuition_history_preserved(self, group: Group) -> None:
        group.adjust_tuition(amount=Decimal(5000), changed_by="Admin")
        group.adjust_tuition(amount=Decimal(5500), changed_by="Admin")
        assert len(group.tuition_history) == 2
        assert group.tuition_amount == Decimal(5500)

    def test_cannot_adjust_tuition_in_terminal_state(self, group: Group) -> None:
        group.cancel()
        with pytest.raises(InvalidGroupStateError):
            group.adjust_tuition(amount=Decimal(5000))


# ---------------------------------------------------------------------------
# Capacity History
# ---------------------------------------------------------------------------


class TestAdjustCapacity:
    def test_adjust_capacity(self, group: Group) -> None:
        entry = group.adjust_capacity(new_capacity=20, reason="Growing demand", changed_by="Admin")
        assert group.capacity == 20
        assert len(group.capacity_history) == 1
        assert entry.capacity == 20
        assert entry.reason == "Growing demand"

    def test_adjust_capacity_emits_event(self, group: Group) -> None:
        group.pull_events()
        group.adjust_capacity(new_capacity=20, reason="Growing demand")
        events = group.pull_events()
        assert len(events) >= 1
        assert isinstance(events[0], CapacityAdjusted)
        assert events[0].new_capacity == 20

    def test_adjust_capacity_increments_version(self, group: Group) -> None:
        group.adjust_capacity(new_capacity=20, reason="Growing demand")
        assert group.version == 2

    def test_capacity_history_preserved(self, group: Group) -> None:
        group.adjust_capacity(new_capacity=15, reason="Initial")
        group.adjust_capacity(new_capacity=20, reason="Expanding")
        assert len(group.capacity_history) == 2
        assert group.capacity == 20

    def test_cannot_adjust_capacity_in_terminal_state(self, group: Group) -> None:
        group.cancel()
        with pytest.raises(InvalidGroupStateError):
            group.adjust_capacity(new_capacity=20, reason="test")

    def test_capacity_reduction_triggers_merge_recommendation_when_low(self, group: Group) -> None:
        group.pull_events()
        group.adjust_capacity(new_capacity=2, reason="Low enrollment")
        events = group.pull_events()
        assert len(events) == 2
        assert isinstance(events[0], CapacityAdjusted)
        assert isinstance(events[1], MergeRecommended)

    def test_capacity_increase_does_not_trigger_merge(self, group: Group) -> None:
        group.pull_events()
        group.adjust_capacity(new_capacity=20, reason="Expanding")
        events = group.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], CapacityAdjusted)


# ---------------------------------------------------------------------------
# Merge Recommendation
# ---------------------------------------------------------------------------


class TestRecommendMerge:
    def test_recommend_merge_records_event(self, group: Group) -> None:
        group.pull_events()
        group.recommend_merge(reason="Low capacity")
        events = group.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], MergeRecommended)
        assert events[0].reason == "Low capacity"


# ---------------------------------------------------------------------------
# Event Collection
# ---------------------------------------------------------------------------


class TestEventCollection:
    def test_pull_events_clears_list(self, group: Group) -> None:
        group.pull_events()
        group.activate()
        events = group.pull_events()
        assert len(events) == 1
        assert group.pull_events() == []

    def test_multiple_events_collected(self, group: Group) -> None:
        group.pull_events()
        group.activate()
        group.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        events = group.pull_events()
        assert len(events) == 2

    def test_events_have_aggregate_id(self, group: Group) -> None:
        group.pull_events()
        group.activate()
        events = group.pull_events()
        for e in events:
            assert e.aggregate_id == group.id


# ---------------------------------------------------------------------------
# Version Tracking
# ---------------------------------------------------------------------------


class TestVersion:
    def test_starts_at_one(self, group: Group) -> None:
        assert group.version == 1

    def test_increments_on_each_mutation(self, group: Group) -> None:
        group.activate()
        v1 = group.version
        group.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        v2 = group.version
        group.edit_name("v2")
        v3 = group.version
        assert v1 == 2
        assert v2 == 3
        assert v3 == 4


# ---------------------------------------------------------------------------
# Invalid Transitions
# ---------------------------------------------------------------------------


class TestInvalidTransitions:
    def test_cannot_close_from_planned(self, group: Group) -> None:
        with pytest.raises(InvalidGroupStateError):
            group.close()

    def test_cannot_cancel_from_active(self, group: Group) -> None:
        group.activate()
        with pytest.raises(InvalidGroupStateError):
            group.cancel()

    def test_cannot_activate_from_closed(self, group: Group) -> None:
        group.activate()
        group.close()
        with pytest.raises(InvalidGroupStateError):
            group.activate()

    def test_cannot_deactivate_from_planned(self, group: Group) -> None:
        with pytest.raises(InvalidGroupStateError):
            group.deactivate()

    def test_terminal_states_reject_all_mutations(self, group: Group) -> None:
        group.cancel()
        with pytest.raises(InvalidGroupStateError):
            group.activate()
        with pytest.raises(InvalidGroupStateError):
            group.edit_name("test")
        with pytest.raises(InvalidGroupStateError):
            group.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        with pytest.raises(InvalidGroupStateError):
            group.adjust_tuition(amount=Decimal(1000))
        with pytest.raises(InvalidGroupStateError):
            group.adjust_capacity(new_capacity=10, reason="test")
