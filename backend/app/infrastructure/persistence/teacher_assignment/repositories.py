from __future__ import annotations

from datetime import date

from sqlalchemy import insert, or_, select, update
from sqlalchemy.orm import Session

from app.domains.shared.exceptions import ConflictError
from app.domains.teacher_assignment.entities.group_teacher_assignment import (
    GroupTeacherAssignment,
)
from app.domains.teacher_assignment.entities.teacher_subject_capability import (
    TeacherSubjectCapability,
)
from app.domains.teacher_assignment.identifiers import (
    GroupTeacherAssignmentId,
    TeacherSubjectCapabilityId,
)
from app.domains.teacher_assignment.repositories import (
    GroupTeacherAssignmentRepository,
    TeacherSubjectCapabilityRepository,
)
from app.domains.teacher_assignment.value_objects import AssignmentRole
from app.infrastructure.persistence.teacher_assignment.mappers import (
    assignment_to_row,
    capability_to_row,
    row_to_assignment,
    row_to_capability,
)
from app.infrastructure.persistence.teacher_assignment.tables import (
    group_teacher_assignment_table,
    teacher_subject_capability_table,
)


class SqlAlchemyGroupTeacherAssignmentRepository(GroupTeacherAssignmentRepository):
    """Tenant-scoped (R14), commit-free, version-guarded."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(
                group_teacher_assignment_table.c.tenant_id == self._tenant_id
            )
        return query

    def get_by_id(self, assignment_id: GroupTeacherAssignmentId) -> GroupTeacherAssignment | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(group_teacher_assignment_table).where(
                        group_teacher_assignment_table.c.id == str(assignment_id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_assignment(row) if row is not None else None

    def list_by_tenant(self, tenant_id: str) -> list[GroupTeacherAssignment]:
        rows = (
            self._session.execute(
                select(group_teacher_assignment_table)
                .where(group_teacher_assignment_table.c.tenant_id == tenant_id)
                .order_by(group_teacher_assignment_table.c.created_at)
            )
            .mappings()
            .all()
        )
        return [row_to_assignment(r) for r in rows]

    def list_by_group(self, tenant_id: str, group_id: str) -> list[GroupTeacherAssignment]:
        rows = (
            self._session.execute(
                select(group_teacher_assignment_table)
                .where(group_teacher_assignment_table.c.tenant_id == tenant_id)
                .where(group_teacher_assignment_table.c.group_id == group_id)
                .order_by(group_teacher_assignment_table.c.effective_from)
            )
            .mappings()
            .all()
        )
        return [row_to_assignment(r) for r in rows]

    def list_by_teacher(self, tenant_id: str, teacher_id: str) -> list[GroupTeacherAssignment]:
        rows = (
            self._session.execute(
                select(group_teacher_assignment_table)
                .where(group_teacher_assignment_table.c.tenant_id == tenant_id)
                .where(group_teacher_assignment_table.c.teacher_id == teacher_id)
                .order_by(group_teacher_assignment_table.c.effective_from)
            )
            .mappings()
            .all()
        )
        return [row_to_assignment(r) for r in rows]

    def find_overlapping_primary(
        self,
        tenant_id: str,
        group_id: str,
        effective_from: date,
        effective_to: date | None,
    ) -> list[GroupTeacherAssignment]:
        stmt = (
            select(group_teacher_assignment_table)
            .where(group_teacher_assignment_table.c.tenant_id == tenant_id)
            .where(group_teacher_assignment_table.c.group_id == group_id)
            .where(group_teacher_assignment_table.c.role == AssignmentRole.PRIMARY.value)
            .where(
                or_(
                    group_teacher_assignment_table.c.effective_to.is_(None),
                    group_teacher_assignment_table.c.effective_to > effective_from,
                )
            )
        )
        if effective_to is not None:
            stmt = stmt.where(group_teacher_assignment_table.c.effective_from < effective_to)
        rows = self._session.execute(stmt).mappings().all()
        return [row_to_assignment(r) for r in rows]

    def add(self, assignment: GroupTeacherAssignment) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(group_teacher_assignment_table).values(
                **assignment_to_row(assignment, tenant_id=self._tenant_id)
            )
        )

    def update(self, assignment: GroupTeacherAssignment) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = assignment._base_version
        result = self._session.execute(
            self._scoped(
                update(group_teacher_assignment_table)
                .where(group_teacher_assignment_table.c.id == str(assignment.id))
                .where(group_teacher_assignment_table.c.version == expected_version)
            ).values(**assignment_to_row(assignment, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="GroupTeacherAssignment",
                detail=(f"Assignment {assignment.id} was modified by another transaction"),
            )
        assignment._base_version = assignment.version


class SqlAlchemyTeacherSubjectCapabilityRepository(TeacherSubjectCapabilityRepository):
    """Tenant-scoped (R14), commit-free, version-guarded."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(
                teacher_subject_capability_table.c.tenant_id == self._tenant_id
            )
        return query

    def get_by_id(self, capability_id: TeacherSubjectCapabilityId) -> TeacherSubjectCapability | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(teacher_subject_capability_table).where(
                        teacher_subject_capability_table.c.id == str(capability_id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_capability(row) if row is not None else None

    def list_by_tenant(self, tenant_id: str) -> list[TeacherSubjectCapability]:
        rows = (
            self._session.execute(
                select(teacher_subject_capability_table)
                .where(teacher_subject_capability_table.c.tenant_id == tenant_id)
                .order_by(teacher_subject_capability_table.c.created_at)
            )
            .mappings()
            .all()
        )
        return [row_to_capability(r) for r in rows]

    def list_by_teacher(self, tenant_id: str, teacher_id: str) -> list[TeacherSubjectCapability]:
        rows = (
            self._session.execute(
                select(teacher_subject_capability_table)
                .where(teacher_subject_capability_table.c.tenant_id == tenant_id)
                .where(teacher_subject_capability_table.c.teacher_id == teacher_id)
                .order_by(teacher_subject_capability_table.c.effective_from)
            )
            .mappings()
            .all()
        )
        return [row_to_capability(r) for r in rows]

    def find_overlapping(
        self,
        tenant_id: str,
        teacher_id: str,
        subject_id: str,
        effective_from: date,
        effective_to: date | None,
    ) -> list[TeacherSubjectCapability]:
        stmt = (
            select(teacher_subject_capability_table)
            .where(teacher_subject_capability_table.c.tenant_id == tenant_id)
            .where(teacher_subject_capability_table.c.teacher_id == teacher_id)
            .where(teacher_subject_capability_table.c.subject_id == subject_id)
            .where(
                or_(
                    teacher_subject_capability_table.c.effective_to.is_(None),
                    teacher_subject_capability_table.c.effective_to > effective_from,
                )
            )
        )
        if effective_to is not None:
            stmt = stmt.where(teacher_subject_capability_table.c.effective_from < effective_to)
        rows = self._session.execute(stmt).mappings().all()
        return [row_to_capability(r) for r in rows]

    def add(self, capability: TeacherSubjectCapability) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(teacher_subject_capability_table).values(
                **capability_to_row(capability, tenant_id=self._tenant_id)
            )
        )

    def update(self, capability: TeacherSubjectCapability) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = capability._base_version
        result = self._session.execute(
            self._scoped(
                update(teacher_subject_capability_table)
                .where(teacher_subject_capability_table.c.id == str(capability.id))
                .where(teacher_subject_capability_table.c.version == expected_version)
            ).values(**capability_to_row(capability, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="TeacherSubjectCapability",
                detail=(f"Capability {capability.id} was modified by another transaction"),
            )
        capability._base_version = capability.version


__all__ = [
    "SqlAlchemyGroupTeacherAssignmentRepository",
    "SqlAlchemyTeacherSubjectCapabilityRepository",
]
