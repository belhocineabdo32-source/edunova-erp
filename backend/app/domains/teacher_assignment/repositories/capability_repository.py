from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from app.domains.teacher_assignment.entities.teacher_subject_capability import (
    TeacherSubjectCapability,
)
from app.domains.teacher_assignment.identifiers import TeacherSubjectCapabilityId


class TeacherSubjectCapabilityRepository(ABC):
    """Teacher -> Subject capability repository (tenant-owned, R14)."""

    @abstractmethod
    def get_by_id(
        self, capability_id: TeacherSubjectCapabilityId
    ) -> TeacherSubjectCapability | None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[TeacherSubjectCapability]: ...

    @abstractmethod
    def list_by_teacher(
        self, tenant_id: str, teacher_id: str
    ) -> list[TeacherSubjectCapability]: ...

    @abstractmethod
    def find_overlapping(
        self,
        tenant_id: str,
        teacher_id: str,
        subject_id: str,
        effective_from: date,
        effective_to: date | None,
    ) -> list[TeacherSubjectCapability]:
        """Existing capabilities for (teacher, subject) whose interval
        overlaps [effective_from, effective_to) — used to keep capabilities
        non-overlapping/historical."""

    @abstractmethod
    def add(self, capability: TeacherSubjectCapability) -> None: ...

    @abstractmethod
    def update(self, capability: TeacherSubjectCapability) -> None: ...
