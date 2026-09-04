"""MAS Academic Content Knowledge Base — domain repository contracts.

Framework-free (no SQLAlchemy / infrastructure imports). Concrete
``SqlAlchemy*`` implementations live in
``app.infrastructure.persistence.academic_content.repositories`` and inherit
these contracts, following the Books / Document-Engine convention.

Every repository is tenant-scoped and commit-free (UoW-owned). A ``None``
tenant_id means unscoped (framework/admin use only).
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.academic_content.entities import (
    AcademicLesson,
    AcademicSkill,
    AcademicUnit,
    AgeGroup,
    AssessmentMapping,
    AssessmentPlan,
    AssessmentSection,
    BookLevelMapping,
    LearningObjective,
    MasLevel,
)


class MasLevelRepository(ABC):
    @abstractmethod
    def add(self, e: MasLevel) -> None: ...

    @abstractmethod
    def exists_number(self, tenant_id: str, mas_level_number: int) -> bool: ...

    @abstractmethod
    def get_by_id(self, _id: str) -> MasLevel | None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[MasLevel]: ...


class AgeGroupRepository(ABC):
    @abstractmethod
    def add(self, e: AgeGroup) -> None: ...

    @abstractmethod
    def exists_for_level(self, tenant_id: str, mas_level_id: str) -> bool: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[AgeGroup]: ...


class BookLevelMappingRepository(ABC):
    @abstractmethod
    def add(self, e: BookLevelMapping) -> None: ...

    @abstractmethod
    def exists(
        self, tenant_id: str, source_book_id: str, mas_level_id: str,
        half: str | None,
    ) -> bool: ...

    @abstractmethod
    def list_by_mas_level(
        self, tenant_id: str, mas_level_id: str,
    ) -> list[BookLevelMapping]: ...


class AcademicUnitRepository(ABC):
    @abstractmethod
    def add(self, e: AcademicUnit) -> None: ...

    @abstractmethod
    def exists(
        self, tenant_id: str, source_book_id: str, unit_number: int,
    ) -> bool: ...

    @abstractmethod
    def list_by_book(
        self, tenant_id: str, source_book_id: str,
    ) -> list[AcademicUnit]: ...


class AcademicLessonRepository(ABC):
    @abstractmethod
    def add(self, e: AcademicLesson) -> None: ...

    @abstractmethod
    def exists(
        self, tenant_id: str, unit_id: str, lesson_number: int,
    ) -> bool: ...

    @abstractmethod
    def list_by_unit(
        self, tenant_id: str, unit_id: str,
    ) -> list[AcademicLesson]: ...


class AcademicSkillRepository(ABC):
    @abstractmethod
    def add(self, e: AcademicSkill) -> None: ...

    @abstractmethod
    def exists(
        self, tenant_id: str, subject_token: str, code: str,
    ) -> bool: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[AcademicSkill]: ...


class LearningObjectiveRepository(ABC):
    @abstractmethod
    def add(self, e: LearningObjective) -> None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[LearningObjective]: ...


class AssessmentSectionRepository(ABC):
    @abstractmethod
    def add(self, e: AssessmentSection) -> None: ...

    @abstractmethod
    def exists(
        self, tenant_id: str, series: str, section_code: str,
    ) -> bool: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[AssessmentSection]: ...


class AssessmentPlanRepository(ABC):
    @abstractmethod
    def add(self, e: AssessmentPlan) -> None: ...

    @abstractmethod
    def exists(
        self, tenant_id: str, test_type: str, series: str | None,
    ) -> bool: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[AssessmentPlan]: ...


class AssessmentMappingRepository(ABC):
    @abstractmethod
    def add(self, e: AssessmentMapping) -> None: ...

    @abstractmethod
    def exists(
        self, tenant_id: str, plan_id: str, section_id: str,
    ) -> bool: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[AssessmentMapping]: ...
