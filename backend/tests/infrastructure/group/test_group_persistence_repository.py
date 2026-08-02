from __future__ import annotations

from decimal import Decimal
from uuid import UUID

import pytest

from app.domains.group.entities.group import Group
from app.domains.group.value_objects.group_status import GroupStatus
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)


def _create_group(
    name: str = "GRP-ENG-L1",
    code: str = "ENG",
    program_name: str = "English",
    capacity: int = 15,
) -> Group:
    return Group.create(
        name=name,
        program_code=code,
        program_name=program_name,
        level_code="L1",
        level_name="Beginner",
        capacity=capacity,
    )


class TestSqlAlchemyGroupRepository:
    def test_add_and_get_by_id(self, repo: SqlAlchemyGroupRepository, session):
        group = _create_group()
        repo.add(group)
        session.flush()

        loaded = repo.get_by_id(group.id)
        assert loaded is not None
        assert loaded.name == "GRP-ENG-L1"
        assert loaded.status == GroupStatus.PLANNED
        assert loaded.version == 1

    def test_get_by_id_returns_none_when_not_found(
        self, repo: SqlAlchemyGroupRepository
    ):
        loaded = repo.get_by_id("nonexistent")
        assert loaded is None

    def test_update_scalar_fields(self, repo: SqlAlchemyGroupRepository, session):
        group = _create_group()
        repo.add(group)
        session.flush()

        loaded = repo.get_by_id(group.id)
        assert loaded is not None
        loaded.activate()
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(group.id)
        assert reloaded is not None
        assert reloaded.status == GroupStatus.ACTIVE
        assert reloaded.version == 2

    def test_update_with_teacher_assignments(
        self, repo: SqlAlchemyGroupRepository, session
    ):
        group = _create_group()
        repo.add(group)
        session.flush()

        loaded = repo.get_by_id(group.id)
        assert loaded is not None
        loaded.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(group.id)
        assert reloaded is not None
        assert len(reloaded.teacher_assignments) == 1
        assert reloaded.teacher_assignments[0].teacher_id == "T1"

    def test_update_with_schedule_assignments(
        self, repo: SqlAlchemyGroupRepository, session
    ):
        group = _create_group()
        repo.add(group)
        session.flush()

        loaded = repo.get_by_id(group.id)
        assert loaded is not None
        loaded.assign_schedule(days=("MON", "WED"), time_slot="09:00", room="R101")
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(group.id)
        assert reloaded is not None
        assert len(reloaded.schedule_assignments) == 1
        assert reloaded.schedule_assignments[0].time_slot == "09:00"

    def test_update_with_tuition_history(
        self, repo: SqlAlchemyGroupRepository, session
    ):
        group = _create_group()
        repo.add(group)
        session.flush()

        loaded = repo.get_by_id(group.id)
        assert loaded is not None
        loaded.adjust_tuition(amount=Decimal(5000), changed_by="Admin")
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(group.id)
        assert reloaded is not None
        assert len(reloaded.tuition_history) == 1
        assert reloaded.tuition_amount == Decimal(5000)

    def test_update_with_capacity_history(
        self, repo: SqlAlchemyGroupRepository, session
    ):
        group = _create_group()
        repo.add(group)
        session.flush()

        loaded = repo.get_by_id(group.id)
        assert loaded is not None
        loaded.adjust_capacity(new_capacity=20, reason="Expanding", changed_by="Admin")
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(group.id)
        assert reloaded is not None
        assert len(reloaded.capacity_history) == 1
        assert reloaded.capacity == 20

    def test_optimistic_locking_conflict(
        self, repo: SqlAlchemyGroupRepository, session
    ):
        group = _create_group()
        repo.add(group)
        session.flush()

        session.expire_all()

        obj1 = repo.get_by_id(group.id)
        obj2 = repo.get_by_id(group.id)
        assert obj1 is not None
        assert obj2 is not None

        obj1.activate()
        repo.update(obj1)
        session.flush()

        obj2.activate()
        with pytest.raises(ConflictError):
            repo.update(obj2)

    def test_list_by_status(self, repo: SqlAlchemyGroupRepository, session):
        g1 = _create_group("GRP-ENG-L1", "ENG", "English")
        g2 = _create_group("GRP-FR-A1", "FR", "French")
        g2.activate()
        repo.add(g1)
        repo.add(g2)
        session.flush()

        planned = repo.list_by_status(GroupStatus.PLANNED)
        assert len(planned) == 1
        assert planned[0].name == "GRP-ENG-L1"

        active = repo.list_by_status(GroupStatus.ACTIVE)
        assert len(active) == 1
        assert active[0].name == "GRP-FR-A1"

    def test_list_by_status_returns_empty(
        self, repo: SqlAlchemyGroupRepository
    ):
        groups = repo.list_by_status(GroupStatus.ACTIVE)
        assert groups == []

    def test_exists_by_name(self, repo: SqlAlchemyGroupRepository, session):
        group = _create_group("GRP-ENG-L1", "ENG", "English")
        repo.add(group)
        session.flush()

        assert repo.exists_by_name("GRP-ENG-L1") is True
        assert repo.exists_by_name("NONEXISTENT") is False

    def test_exists_by_id(self, repo: SqlAlchemyGroupRepository, session):
        group = _create_group("GRP-ENG-L1", "ENG", "English")
        repo.add(group)
        session.flush()

        assert repo.exists_by_id(group.id) is True
        assert repo.exists_by_id("not-found") is False

    def test_list_all(self, repo: SqlAlchemyGroupRepository, session):
        repo.add(_create_group("GRP-ENG-L1", "ENG", "English"))
        repo.add(_create_group("GRP-FR-A1", "FR", "French"))
        session.flush()

        groups = repo.list_all()
        assert len(groups) == 2
        names = {g.name for g in groups}
        assert names == {"GRP-ENG-L1", "GRP-FR-A1"}

    def test_list_all_returns_empty(
        self, repo: SqlAlchemyGroupRepository
    ):
        groups = repo.list_all()
        assert groups == []

    def test_remove(self, repo: SqlAlchemyGroupRepository, session):
        group = _create_group()
        repo.add(group)
        session.flush()

        repo.remove(group)
        session.flush()

        assert repo.get_by_id(group.id) is None

    def test_next_id_returns_uuid_string(
        self, repo: SqlAlchemyGroupRepository
    ):
        id1 = repo.next_id()
        id2 = repo.next_id()
        assert id1 != id2
        UUID(id1)
        UUID(id2)

    def test_update_with_multiple_histories(
        self, repo: SqlAlchemyGroupRepository, session
    ):
        group = _create_group()
        repo.add(group)
        session.flush()

        loaded = repo.get_by_id(group.id)
        assert loaded is not None
        loaded.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        loaded.assign_schedule(days=("MON",), time_slot="09:00")
        loaded.adjust_tuition(amount=Decimal(5000), changed_by="Admin")
        loaded.adjust_capacity(new_capacity=20, reason="Expanding")
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(group.id)
        assert reloaded is not None
        assert len(reloaded.teacher_assignments) == 1
        assert len(reloaded.schedule_assignments) == 1
        assert len(reloaded.tuition_history) == 1
        assert len(reloaded.capacity_history) == 1
        assert reloaded.version == 5

    def test_history_persistence_across_updates(
        self, repo: SqlAlchemyGroupRepository, session
    ):
        group = _create_group()
        repo.add(group)
        session.flush()

        loaded = repo.get_by_id(group.id)
        assert loaded is not None
        loaded.assign_teacher(teacher_id="T1", teacher_name="John", from_lesson=1)
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(group.id)
        assert reloaded is not None
        assert len(reloaded.teacher_assignments) == 1

        reloaded.assign_teacher(teacher_id="T2", teacher_name="Jane", from_lesson=5)
        repo.update(reloaded)
        session.flush()

        reloaded2 = repo.get_by_id(group.id)
        assert reloaded2 is not None
        assert len(reloaded2.teacher_assignments) == 2
        assert reloaded2.teacher_assignments[0].teacher_id == "T1"
        assert reloaded2.teacher_assignments[1].teacher_id == "T2"
