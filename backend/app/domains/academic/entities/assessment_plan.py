from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class AssessmentPlan(Entity[UUID]):
    name: str = ""
    description: str = ""
