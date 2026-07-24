from dataclasses import dataclass, field
from uuid import UUID, uuid4


@dataclass
class AssessmentPlan:
    id: UUID = field(default_factory=uuid4)
    name: str = ""
    description: str = ""
