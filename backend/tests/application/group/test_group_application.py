from __future__ import annotations

from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.application.group.commands import (
    ActivateGroupCommand,
    AdjustCapacityCommand,
    AdjustTuitionCommand,
    AssignScheduleCommand,
    AssignTeacherCommand,
    CancelGroupCommand,
    CloseGroupCommand,
    CreateGroupCommand,
    DeactivateGroupCommand,
    EditGroupNameCommand,
    RecommendMergeCommand,
)
from app.application.group.handlers import (
    ActivateGroupHandler,
    AdjustCapacityHandler,
    AdjustTuitionHandler,
    AssignScheduleHandler,
    AssignTeacherHandler,
    CancelGroupHandler,
    CloseGroupHandler,
    CreateGroupHandler,
    DeactivateGroupHandler,
    EditGroupNameHandler,
    GetGroupByIdHandler,
    ListGroupsByStatusHandler,
    ListGroupsHandler,
    RecommendMergeHandler,
)
from app.application.group.queries import (
    GetGroupByIdQuery,
    ListGroupsByStatusQuery,
    ListGroupsQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.group.entities.group import Group
from app.domains.group.repositories import GroupRepository
from app.domains.group.value_objects.group_status import GroupStatus

# ---------------------------------------------------------------------------
# InMemoryGroupRepository
# ---------------------------------------------------------------------------


class InMemoryGroupRepository(GroupRepository):
    def __init__(self) -> None:
        self._groups: dict[str, Group] = {}

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, group: Group) -> None:
        self._groups[group.id] = group

    def get_by_id(self, group_id: str) -> Group | None:
        return self._groups.get(group_id)

    def exists_by_id(self, id: str) -> bool:
        return id in self._groups

    def update(self, group: Group) -> None:
        if group.id not in self._groups:
            raise ValueError(f"Group {group.id} not found")
        self._groups[group.id] = group

    def list_all(self) -> list[Group]:
        return list(self._groups.values())

    def list_by_status(self, status: str) -> list[Group]:
        return [g for g in self._groups.values() if g.status == status]

    def exists_by_name(self, name: str) -> bool:
        return any(g.name == name for g in self._groups.values())

    def get(self, object_id: str) -> Group | None:
        return self.get_by_id(object_id)

    def remove(self, obj: Group) -> None:
        self._groups.pop(obj.id, None)

    def exists(self, **filters: object) -> bool:
        for g in self._groups.values():
            if all(getattr(g, k, None) == v for k, v in filters.items()):
                return True
        return False


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def repo() -> InMemoryGroupRepository:
    return InMemoryGroupRepository()


@pytest.fixture
def uow() -> Mock:
    return Mock(spec=UnitOfWork)


@pytest.fixture
def event_publisher() -> Mock:
    return Mock()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_group(repo: GroupRepository, group_id: str | None = None) -> Group:
    gid = group_id or str(uuid4())
    group = Group.create(
        name="GRP-ENG-L1",
        program_code="ENG",
        program_name="English",
        level_code="L1",
        level_name="Beginner",
        capacity=15,
        group_id=gid,
    )
    repo.add(group)
    return group


def _activate_group(repo: GroupRepository, group_id: str) -> None:
    group = repo.get_by_id(group_id)
    if group:
        group.activate()
        repo.update(group)


# ---------------------------------------------------------------------------
# CreateGroupCommand
# ---------------------------------------------------------------------------


class TestCreateGroupHandler:
    def test_creates_group(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = CreateGroupHandler(repo, uow, event_publisher)
        command = CreateGroupCommand(
            name="GRP-ENG-L1",
            program_code="ENG",
            program_name="English",
            level_code="L1",
            level_name="Beginner",
            capacity=15,
        )
        result = handler.handle(command)
        assert result.is_success
        dto = result.unwrap()
        assert dto.name == "GRP-ENG-L1"
        assert dto.status == GroupStatus.PLANNED
        assert dto.program_code == "ENG"
        assert dto.capacity == 15
        uow.commit.assert_called_once()

    def test_publishes_events(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = CreateGroupHandler(repo, uow, event_publisher)
        command = CreateGroupCommand(
            name="GRP-ENG-L1",
            program_code="ENG",
            program_name="English",
        )
        handler.handle(command)
        event_publisher.publish_many.assert_called_once()


# ---------------------------------------------------------------------------
# ActivateGroupCommand
# ---------------------------------------------------------------------------


class TestActivateGroupHandler:
    def test_activates_group(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = ActivateGroupHandler(repo, uow, event_publisher)
        command = ActivateGroupCommand(group_id=group.id)
        result = handler.handle(command)
        assert result.is_success
        assert result.unwrap().status == GroupStatus.ACTIVE
        uow.commit.assert_called_once()

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = ActivateGroupHandler(repo, uow, event_publisher)
        command = ActivateGroupCommand(group_id="nonexistent")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_from_active(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        _activate_group(repo, group.id)
        handler = ActivateGroupHandler(repo, uow, event_publisher)
        command = ActivateGroupCommand(group_id=group.id)
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# DeactivateGroupCommand
# ---------------------------------------------------------------------------


class TestDeactivateGroupHandler:
    def test_deactivates_group(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        _activate_group(repo, group.id)
        handler = DeactivateGroupHandler(repo, uow, event_publisher)
        command = DeactivateGroupCommand(group_id=group.id)
        result = handler.handle(command)
        assert result.is_success
        assert result.unwrap().status == GroupStatus.INACTIVE

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = DeactivateGroupHandler(repo, uow, event_publisher)
        command = DeactivateGroupCommand(group_id="nonexistent")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_from_planned(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = DeactivateGroupHandler(repo, uow, event_publisher)
        command = DeactivateGroupCommand(group_id=group.id)
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# CloseGroupCommand
# ---------------------------------------------------------------------------


class TestCloseGroupHandler:
    def test_closes_group(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        _activate_group(repo, group.id)
        handler = CloseGroupHandler(repo, uow, event_publisher)
        command = CloseGroupCommand(group_id=group.id, reason="Done")
        result = handler.handle(command)
        assert result.is_success
        assert result.unwrap().status == GroupStatus.CLOSED

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = CloseGroupHandler(repo, uow, event_publisher)
        command = CloseGroupCommand(group_id="nonexistent")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_from_planned(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = CloseGroupHandler(repo, uow, event_publisher)
        command = CloseGroupCommand(group_id=group.id)
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# CancelGroupCommand
# ---------------------------------------------------------------------------


class TestCancelGroupHandler:
    def test_cancels_group(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = CancelGroupHandler(repo, uow, event_publisher)
        command = CancelGroupCommand(group_id=group.id)
        result = handler.handle(command)
        assert result.is_success
        assert result.unwrap().status == GroupStatus.CANCELLED

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = CancelGroupHandler(repo, uow, event_publisher)
        command = CancelGroupCommand(group_id="nonexistent")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


# ---------------------------------------------------------------------------
# EditGroupNameCommand
# ---------------------------------------------------------------------------


class TestEditGroupNameHandler:
    def test_edits_name(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = EditGroupNameHandler(repo, uow, event_publisher)
        command = EditGroupNameCommand(group_id=group.id, new_name="GRP-ENG-L1-v2")
        result = handler.handle(command)
        assert result.is_success
        assert result.unwrap().name == "GRP-ENG-L1-v2"

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = EditGroupNameHandler(repo, uow, event_publisher)
        command = EditGroupNameCommand(group_id="nonexistent", new_name="New")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_terminal_state(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        group.cancel()
        handler = EditGroupNameHandler(repo, uow, event_publisher)
        command = EditGroupNameCommand(group_id=group.id, new_name="New")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# AssignTeacherCommand
# ---------------------------------------------------------------------------


class TestAssignTeacherHandler:
    def test_assigns_teacher(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = AssignTeacherHandler(repo, uow, event_publisher)
        command = AssignTeacherCommand(
            group_id=group.id, teacher_id="T1", teacher_name="John", from_lesson=1
        )
        result = handler.handle(command)
        assert result.is_success
        dto = result.unwrap()
        assert len(dto.teacher_assignments) == 1
        assert dto.teacher_assignments[0].teacher_id == "T1"

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = AssignTeacherHandler(repo, uow, event_publisher)
        command = AssignTeacherCommand(group_id="nonexistent", teacher_id="T1", teacher_name="John")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


# ---------------------------------------------------------------------------
# AssignScheduleCommand
# ---------------------------------------------------------------------------


class TestAssignScheduleHandler:
    def test_assigns_schedule(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = AssignScheduleHandler(repo, uow, event_publisher)
        command = AssignScheduleCommand(
            group_id=group.id, days=("MON", "WED"), time_slot="09:00", room="R101"
        )
        result = handler.handle(command)
        assert result.is_success
        dto = result.unwrap()
        assert len(dto.schedule_assignments) == 1
        assert dto.schedule_assignments[0].time_slot == "09:00"

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = AssignScheduleHandler(repo, uow, event_publisher)
        command = AssignScheduleCommand(group_id="nonexistent", days=("MON",), time_slot="09:00")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


# ---------------------------------------------------------------------------
# AdjustTuitionCommand
# ---------------------------------------------------------------------------


class TestAdjustTuitionHandler:
    def test_adjusts_tuition(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = AdjustTuitionHandler(repo, uow, event_publisher)
        command = AdjustTuitionCommand(group_id=group.id, amount=Decimal(5000), changed_by="Admin")
        result = handler.handle(command)
        assert result.is_success
        dto = result.unwrap()
        assert dto.tuition_amount == "5000"
        assert len(dto.tuition_history) == 1

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = AdjustTuitionHandler(repo, uow, event_publisher)
        command = AdjustTuitionCommand(group_id="nonexistent", amount=Decimal(5000))
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


# ---------------------------------------------------------------------------
# AdjustCapacityCommand
# ---------------------------------------------------------------------------


class TestAdjustCapacityHandler:
    def test_adjusts_capacity(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = AdjustCapacityHandler(repo, uow, event_publisher)
        command = AdjustCapacityCommand(
            group_id=group.id, new_capacity=20, reason="Expanding", changed_by="Admin"
        )
        result = handler.handle(command)
        assert result.is_success
        dto = result.unwrap()
        assert dto.capacity == 20
        assert len(dto.capacity_history) == 1
        assert dto.capacity_history[0].reason == "Expanding"

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = AdjustCapacityHandler(repo, uow, event_publisher)
        command = AdjustCapacityCommand(group_id="nonexistent", new_capacity=20, reason="test")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_rejects_terminal_state(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        group.cancel()
        handler = AdjustCapacityHandler(repo, uow, event_publisher)
        command = AdjustCapacityCommand(group_id=group.id, new_capacity=20, reason="test")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "INVALID_STATE"


# ---------------------------------------------------------------------------
# RecommendMergeCommand
# ---------------------------------------------------------------------------


class TestRecommendMergeHandler:
    def test_recommends_merge(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        group = _create_group(repo)
        handler = RecommendMergeHandler(repo, uow, event_publisher)
        command = RecommendMergeCommand(group_id=group.id, reason="Low capacity")
        result = handler.handle(command)
        assert result.is_success
        event_publisher.publish_many.assert_called_once()

    def test_not_found(self, repo: InMemoryGroupRepository, uow: Mock, event_publisher: Mock):
        handler = RecommendMergeHandler(repo, uow, event_publisher)
        command = RecommendMergeCommand(group_id="nonexistent", reason="Low capacity")
        result = handler.handle(command)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


# ---------------------------------------------------------------------------
# Query Handlers
# ---------------------------------------------------------------------------


class TestGetGroupByIdHandler:
    def test_returns_group(self, repo: InMemoryGroupRepository):
        group = _create_group(repo)
        handler = GetGroupByIdHandler(repo)
        query = GetGroupByIdQuery(group_id=group.id)
        result = handler.handle(query)
        assert result.is_success
        assert result.unwrap().id == group.id

    def test_returns_failure_when_not_found(self, repo: InMemoryGroupRepository):
        handler = GetGroupByIdHandler(repo)
        query = GetGroupByIdQuery(group_id="nonexistent")
        result = handler.handle(query)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestListGroupsHandler:
    def test_returns_all(self, repo: InMemoryGroupRepository):
        _create_group(repo)
        _create_group(repo)
        handler = ListGroupsHandler(repo)
        query = ListGroupsQuery()
        result = handler.handle(query)
        assert result.is_success
        assert len(result.unwrap()) == 2

    def test_returns_empty(self, repo: InMemoryGroupRepository):
        handler = ListGroupsHandler(repo)
        query = ListGroupsQuery()
        result = handler.handle(query)
        assert result.is_success
        assert result.unwrap() == []


class TestListGroupsByStatusHandler:
    def test_returns_filtered(self, repo: InMemoryGroupRepository):
        g1 = _create_group(repo)
        _create_group(repo)
        _activate_group(repo, g1.id)
        handler = ListGroupsByStatusHandler(repo)
        query = ListGroupsByStatusQuery(status=GroupStatus.ACTIVE)
        result = handler.handle(query)
        assert result.is_success
        assert len(result.unwrap()) == 1

    def test_returns_empty_when_none(self, repo: InMemoryGroupRepository):
        handler = ListGroupsByStatusHandler(repo)
        query = ListGroupsByStatusQuery(status=GroupStatus.ACTIVE)
        result = handler.handle(query)
        assert result.is_success
        assert result.unwrap() == []
