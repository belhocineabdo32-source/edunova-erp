from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from app.domains.teacher_assignment.entities.group_teacher_assignment import (
    GroupTeacherAssignment,
)
from app.domains.teacher_assignment.identifiers import GroupTeacherAssignmentId
from app.domains.teacher_assignment.value_objects import AssignmentRole


class GroupTeacherAssignmentRepository(ABC):
    """Canonical Teacher -> Group assignment repository (tenant-owned, R14)."""

    @abstractmethod
    def get_by_id(
        self, assignment_id: GroupTeacherAssignmentId
    ) -> GroupTeacherAssignment | None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[GroupTeacherAssignment]: ...

    @abstractmethod
    def list_by_group(
        self, tenant_id: str, group_id: str
    ) -> list[GroupTeacherAssignment]: ...

    @abstractmethod
    def list_by_teacher(
        self, tenant_id: str, teacher_id: str
    ) -> list[GroupTeacherAssignment]: ...

    @abstractmethod
    def find_overlapping_primary(
        self,
        tenant_id: str,
        group_id: str,
        effective_from: date,
        effective_to: date | None,
    ) -> list[GroupTeacherAssignment]:
        """Existing PRIMARY assignments for the Group whose interval overlaps
        [effective_from, effective_to). R12 — at most one active PRIMARY per
        Group at a given effective time."""

    @abstractmethod
    def add(self, assignment: GroupTeacherAssignment) -> None: ...

    @abstractmethod
    def update(self, assignment: GroupTeacherAssignment) -> None: ...


def intervals_overlap(
    a_from: date, a_to: date | None, b_from: date, b_to: date | None
) -> bool:
    """True when [a_from, a_to) and [b_from, b_to) intersect (NULL = open)."""
    return (a_to is None or a_to > b_from) and (b_to is None or b_to > a_from)


def is_primary(assignment: GroupTeacherAssignment) -> bool:
    return assignment.role == AssignmentRole.PRIMARY
