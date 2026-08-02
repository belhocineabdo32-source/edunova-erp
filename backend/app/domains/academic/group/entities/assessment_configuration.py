from dataclasses import dataclass, field
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class AssessmentConfiguration(Entity[UUID]):
    assessment_types: list[str] = field(default_factory=list)
    trigger_unit_interval: int = 1
    is_active: bool = True
