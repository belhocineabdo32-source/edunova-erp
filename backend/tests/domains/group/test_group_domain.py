"""BCMP-003 (Group BC) — domain aggregate tests per ADR-030 §4/§5.

Production-anchored aggregate: creation invariants (capacity), ratified
lifecycle matrix (valid + rejected transitions + terminal guards), detail
updates (PUT parity surface), delete guard (PLANNING-only), and the event
payload contract (every event carries group_id + tenant_id — §7.3 analog).
"""

from __future__ import annotations

import pytest

from app.domains.group.entities.group import Group
from app.domains.group.events import (
    GroupCreated,
    GroupDeleted,
    GroupStatusChanged,
    GroupUpdated,
)
from app.domains.group.exceptions import (
    InvalidGroupConfigurationError,
    InvalidGroupStateError,
)
from app.domains.group.value_objects.group_status import GroupStatus


def _make(**overrides) -> Group:
    values = {
        "tenant_id": "school-1",
        "subject_id": "subject-1",
        "program_id": "program-1",
        "level_id": "level-1",
        "code": "G-001",
        "name": "Alpha",
    }
    values.update(overrides)
    return Group.create(**values)


class TestCreate:
    def test_creates_in_planning_with_created_event(self):
        group = _make()
        assert group.status is GroupStatus.PLANNING
        assert group.is_active is True
        assert group.version == 1
        (event,) = group.pull_events()
        assert isinstance(event, GroupCreated)
        assert event.group_id == group.id
        assert event.tenant_id == "school-1"
        assert event.subject_id == "subject-1"
        assert event.program_id == "program-1"
        assert event.level_id == "level-1"
        assert event.code == "G-001"
        assert event.name == "Alpha"
        assert event.status == "PLANNING"

    def test_capacity_invariant_min_gt_max_rejected(self):
        with pytest.raises(InvalidGroupConfigurationError):
            _make(min_capacity=30, max_capacity=10)

    def test_boundary_capacity_accepted(self):
        group = _make(min_capacity=10, max_capacity=10)
        assert group.min_capacity == 10
        assert group.max_capacity == 10


class TestTransitions:
    @pytest.mark.parametrize(
        "current,target",
        [
            (GroupStatus.PLANNING, GroupStatus.OPEN),
            (GroupStatus.OPEN, GroupStatus.ACTIVE),
            (GroupStatus.OPEN, GroupStatus.COMPLETED),
            (GroupStatus.ACTIVE, GroupStatus.PAUSED),
            (GroupStatus.ACTIVE, GroupStatus.COMPLETED),
            (GroupStatus.PAUSED, GroupStatus.ACTIVE),
            (GroupStatus.PAUSED, GroupStatus.COMPLETED),
            (GroupStatus.COMPLETED, GroupStatus.ARCHIVED),
        ],
    )
    def test_ratified_transitions(self, current, target):
        group = _make()
        group.pull_events()  # discard GroupCreated
        group.status = current
        group.transition(target)
        assert group.status is target
        (event,) = group.pull_events()
        assert isinstance(event, GroupStatusChanged)
        assert event.group_id == group.id
        assert event.tenant_id == "school-1"
        assert event.old_status == current.value
        assert event.new_status == target.value

    @pytest.mark.parametrize(
        "current,target",
        [
            (GroupStatus.PLANNING, GroupStatus.ACTIVE),  # skip OPEN
            (GroupStatus.PLANNING, GroupStatus.COMPLETED),
            (GroupStatus.PLANNING, GroupStatus.ARCHIVED),
            (GroupStatus.ACTIVE, GroupStatus.OPEN),  # backwards
            (GroupStatus.PAUSED, GroupStatus.PLANNING),
            (GroupStatus.COMPLETED, GroupStatus.ACTIVE),  # terminal revive
            (GroupStatus.ARCHIVED, GroupStatus.COMPLETED),
            (GroupStatus.OPEN, GroupStatus.PAUSED),  # not in matrix
        ],
    )
    def test_rejected_transitions(self, current, target):
        group = _make()
        group.status = current
        with pytest.raises(InvalidGroupStateError):
            group.transition(target)
        assert group.status is current  # no partial state change

    def test_self_transition_rejected(self):
        group = _make()
        with pytest.raises(InvalidGroupStateError):
            group.transition(GroupStatus.PLANNING)

    def test_terminal_states_reject_updates(self):
        for terminal in (GroupStatus.COMPLETED, GroupStatus.ARCHIVED):
            group = _make()
            group.status = terminal
            with pytest.raises(InvalidGroupStateError):
                group.apply_update({"name": "Changed"})
            with pytest.raises(InvalidGroupStateError):
                group.transition(GroupStatus.OPEN)


class TestApplyUpdate:
    def test_updates_details_and_emits_event(self):
        group = _make()
        group.pull_events()  # discard GroupCreated
        group.apply_update({"name": "Alpha Plus", "max_capacity": 40})
        assert group.name == "Alpha Plus"
        assert group.max_capacity == 40
        assert group.version == 2
        (event,) = group.pull_events()
        assert isinstance(event, GroupUpdated)
        assert event.group_id == group.id
        assert event.tenant_id == "school-1"
        assert event.changed["name"] == ("Alpha", "Alpha Plus")
        assert event.changed["max_capacity"] == (30, 40)

    def test_noop_update_emits_nothing(self):
        group = _make()
        group.pull_events()  # discard GroupCreated
        group.apply_update({"name": "Alpha"})
        assert group.pull_events() == []

    def test_status_is_not_a_detail_field(self):
        group = _make()
        with pytest.raises(InvalidGroupStateError):
            group.apply_update({"status": "OPEN"})

    def test_capacity_revalidation_on_update(self):
        group = _make()
        with pytest.raises(InvalidGroupConfigurationError):
            group.apply_update({"min_capacity": 50, "max_capacity": 10})

    def test_is_active_is_plain_attribute(self):
        group = _make()
        group.apply_update({"is_active": False})
        assert group.is_active is False


class TestDeleteGuard:
    def test_planning_group_can_be_marked_deleted(self):
        group = _make()
        group.pull_events()  # discard GroupCreated
        group.mark_deleted()
        (event,) = group.pull_events()
        assert isinstance(event, GroupDeleted)
        assert event.group_id == group.id
        assert event.tenant_id == "school-1"

    @pytest.mark.parametrize(
        "status",
        [GroupStatus.OPEN, GroupStatus.ACTIVE, GroupStatus.PAUSED,
         GroupStatus.COMPLETED, GroupStatus.ARCHIVED],
    )
    def test_non_planning_deletion_rejected(self, status):
        group = _make()
        group.status = status
        with pytest.raises(InvalidGroupStateError):
            group.mark_deleted()


class TestStatusVocabulary:
    def test_members_are_storage_name_tokens(self):
        # ADR-030 §4: enum values == PG enum "groupstatus" NAME tokens.
        assert [s.value for s in GroupStatus] == [
            "PLANNING", "OPEN", "ACTIVE", "PAUSED", "COMPLETED", "ARCHIVED",
        ]
