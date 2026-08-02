from __future__ import annotations

from dataclasses import dataclass, field

from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class AssessmentDefinition(Entity[str]):
    id: str  # was definition_id
    program_id: str
    assessment_type: AssessmentType
    skills_evaluated: list[str] = field(default_factory=list)
    pass_threshold: float = 60.0
    max_retakes: int = 2
    is_active: bool = True
