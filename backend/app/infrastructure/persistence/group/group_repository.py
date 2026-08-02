from __future__ import annotations

from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.group.entities.group import Group
from app.domains.group.repositories import GroupRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.group.group_mapper import (
    capacity_history_entry_to_row,
    group_to_row,
    row_to_capacity_history_entry,
    row_to_group,
    row_to_schedule_assignment,
    row_to_teacher_assignment,
    row_to_tuition_history_entry,
    schedule_assignment_to_row,
    teacher_assignment_to_row,
    tuition_history_entry_to_row,
)
from app.infrastructure.persistence.group.group_table import (
    group_capacity_history_table,
    group_schedule_assignment_table,
    group_table,
    group_teacher_assignment_table,
    group_tuition_history_table,
)


class SqlAlchemyGroupRepository(GroupRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, group: Group) -> None:
        self._session.execute(
            insert(group_table).values(**group_to_row(group))
        )
        self._save_children(group)

    def get_by_id(self, group_id: str) -> Group | None:
        group_row = self._session.execute(
            select(group_table).where(group_table.c.id == group_id)
        ).mappings().one_or_none()
        if group_row is None:
            return None

        group_obj = row_to_group(group_row)

        teacher_rows = self._session.execute(
            select(group_teacher_assignment_table)
            .where(group_teacher_assignment_table.c.group_id == group_id)
            .order_by(group_teacher_assignment_table.c.assigned_at)
        ).mappings().all()
        for r in teacher_rows:
            group_obj.teacher_assignments.append(row_to_teacher_assignment(r))

        schedule_rows = self._session.execute(
            select(group_schedule_assignment_table)
            .where(group_schedule_assignment_table.c.group_id == group_id)
            .order_by(group_schedule_assignment_table.c.assigned_at)
        ).mappings().all()
        for r in schedule_rows:
            group_obj.schedule_assignments.append(row_to_schedule_assignment(r))

        tuition_rows = self._session.execute(
            select(group_tuition_history_table)
            .where(group_tuition_history_table.c.group_id == group_id)
            .order_by(group_tuition_history_table.c.effective_from)
        ).mappings().all()
        for r in tuition_rows:
            group_obj.tuition_history.append(row_to_tuition_history_entry(r))

        capacity_rows = self._session.execute(
            select(group_capacity_history_table)
            .where(group_capacity_history_table.c.group_id == group_id)
            .order_by(group_capacity_history_table.c.changed_at)
        ).mappings().all()
        for r in capacity_rows:
            group_obj.capacity_history.append(row_to_capacity_history_entry(r))

        return group_obj

    def exists_by_id(self, id: str) -> bool:
        result = self._session.execute(
            select(group_table.c.id).where(group_table.c.id == id)
        ).first()
        return result is not None

    def update(self, group: Group) -> None:
        expected_version = group._base_token.version
        result = self._session.execute(
            update(group_table)
            .where(group_table.c.id == group.id)
            .where(group_table.c.version == expected_version)
            .values(**group_to_row(group))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Group",
                detail=f"Group {group.id} was modified by another transaction",
            )

        self._delete_children(group.id)
        self._save_children(group)

    def list_all(self) -> list[Group]:
        rows = self._session.execute(
            select(group_table).order_by(group_table.c.name)
        ).mappings().all()
        return [row_to_group(r) for r in rows]

    def list_by_status(self, status: str) -> list[Group]:
        rows = self._session.execute(
            select(group_table)
            .where(group_table.c.status == status)
            .order_by(group_table.c.name)
        ).mappings().all()
        return [row_to_group(r) for r in rows]

    def exists_by_name(self, name: str) -> bool:
        result = self._session.execute(
            select(group_table.c.id)
            .where(group_table.c.name == name)
        ).first()
        return result is not None

    def get(self, object_id: str) -> Group | None:
        return self.get_by_id(object_id)

    def remove(self, obj: Group) -> None:
        self._delete_children(obj.id)
        self._session.execute(
            delete(group_table).where(group_table.c.id == obj.id)
        )

    def exists(self, **filters: object) -> bool:
        query = select(group_table.c.id)
        for key, value in filters.items():
            column = getattr(group_table.c, key, None)
            if column is not None:
                query = query.where(column == value)
            else:
                msg = f"Unknown filter column: {key}"
                raise ValueError(msg)
        result = self._session.execute(query).first()
        return result is not None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _save_children(self, group: Group) -> None:
        for ta in group.teacher_assignments:
            self._session.execute(
                insert(group_teacher_assignment_table).values(**teacher_assignment_to_row(ta, group.id))
            )
        for sa in group.schedule_assignments:
            self._session.execute(
                insert(group_schedule_assignment_table).values(**schedule_assignment_to_row(sa, group.id))
            )
        for te in group.tuition_history:
            self._session.execute(
                insert(group_tuition_history_table).values(**tuition_history_entry_to_row(te, group.id))
            )
        for ce in group.capacity_history:
            self._session.execute(
                insert(group_capacity_history_table).values(**capacity_history_entry_to_row(ce, group.id))
            )

    def _delete_children(self, group_id: str) -> None:
        self._session.execute(
            delete(group_teacher_assignment_table).where(
                group_teacher_assignment_table.c.group_id == group_id
            )
        )
        self._session.execute(
            delete(group_schedule_assignment_table).where(
                group_schedule_assignment_table.c.group_id == group_id
            )
        )
        self._session.execute(
            delete(group_tuition_history_table).where(
                group_tuition_history_table.c.group_id == group_id
            )
        )
        self._session.execute(
            delete(group_capacity_history_table).where(
                group_capacity_history_table.c.group_id == group_id
            )
        )
