from __future__ import annotations

from dataclasses import dataclass

from app.domains.workflow.events.base_event import WorkflowDomainEvent
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.transition_id import TransitionId


@dataclass(frozen=True, kw_only=True)
class TransitionFailed(WorkflowDomainEvent):
    execution_id: str
    transition_id: TransitionId
    from_step_id: StepId
    to_step_id: StepId
    reason: str
