from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class AssessmentType:
    name: str
    weight: Decimal
    passing_grade: Decimal | None = None


@dataclass
class AssessmentPlan:
    id: str
    level_id: str
    passing_grade: Decimal = Decimal(50)
    assessment_types: list[AssessmentType] = field(default_factory=list)
    max_attempts: int = 1
    description: str | None = None

    def add_assessment_type(self, name: str, weight: Decimal) -> None:
        total_weight = sum(at.weight for at in self.assessment_types) + weight
        if total_weight > Decimal(100):
            raise ValueError("Total assessment weight must not exceed 100%")
        self.assessment_types.append(
            AssessmentType(name=name, weight=weight, passing_grade=self.passing_grade)
        )
