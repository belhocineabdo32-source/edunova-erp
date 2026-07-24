from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class AssessmentPlanAssigned:
    level_id: str
    assessment_plan_id: UUID
    program_id: str
