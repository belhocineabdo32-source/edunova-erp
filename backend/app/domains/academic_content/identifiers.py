"""MAS Academic Content Knowledge Base — strongly typed identifiers.

Every aggregate/entity id subclasses the Shared Kernel ``Identifier[str]``
(ADR-024) so ids are opaque-but-comparable and never silently swapped.
"""
from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class _AcademicId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, self.__class__.__name__)
        super().__init__(value)


class MasLevelId(_AcademicId):
    """MAS Level 1-12 reference id (school-specific progression)."""


class AgeGroupId(_AcademicId):
    """Age/audience metadata id (kept separate from student age)."""


class BookLevelMappingId(_AcademicId):
    """Physical book -> MAS Level mapping id (one physical book, many rows)."""


class AcademicUnitId(_AcademicId):
    """Unit id (belongs to a physical book)."""


class AcademicLessonId(_AcademicId):
    """Lesson id (belongs to a unit; type is source-derived)."""


class AcademicSkillId(_AcademicId):
    """Reusable skill vocabulary id (per subject token)."""


class LearningObjectiveId(_AcademicId):
    """Learning objective id (often SOURCE_DATA_REQUIRED)."""


class AssessmentSectionId(_AcademicId):
    """Per-section, series-configurable scoring id."""


class AssessmentPlanId(_AcademicId):
    """Assessment blueprint / test-catalog id."""


class AssessmentMappingId(_AcademicId):
    """Plan -> section linkage id."""
