from dataclasses import dataclass, field


@dataclass
class AssessmentConfiguration:
    assessment_types: list[str] = field(default_factory=list)
    trigger_unit_interval: int = 1
    is_active: bool = True
