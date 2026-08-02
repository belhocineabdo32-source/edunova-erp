from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.domains.shared import Entity
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.step_name import StepName
from app.domains.workflow.value_objects.step_type import StepType


@dataclass(kw_only=True)
class WorkflowStep(Entity[str]):
    step_id: StepId
    name: StepName
    step_type: StepType
    order: int
    configuration: dict[str, Any] = field(default_factory=dict)
    assigned_role: str | None = None
