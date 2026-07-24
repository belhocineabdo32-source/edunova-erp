from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.domains.academic.entities.assessment_plan import AssessmentPlan
from app.domains.academic.entities.book_package import BookPackage
from app.domains.academic.value_objects.level_code import LevelCode


@dataclass
class Level:
    id: str
    program_id: str
    code: LevelCode
    name: str
    display_order: int = 1
    is_active: bool = True
    book_package: BookPackage | None = None
    assessment_plan: AssessmentPlan | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
