from __future__ import annotations

from dataclasses import dataclass

from app.domains.workflow.events.base_event import WorkflowDomainEvent
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.step_name import StepName


@dataclass(frozen=True, kw_only=True)
class StepCompleted(WorkflowDomainEvent):
    execution_id: str
    step_id: StepId
    step_name: StepName
    decision: str | None = None
