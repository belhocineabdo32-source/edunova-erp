from __future__ import annotations

from dataclasses import dataclass, field

from app.domains.shared import ValueObject
from app.domains.workflow.value_objects.action_type import ActionType
from app.domains.workflow.value_objects.condition_type import ConditionType
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.transition_id import TransitionId


@dataclass(frozen=True, kw_only=True)
class Transition(ValueObject):
    transition_id: TransitionId
    from_step_id: StepId
    to_step_id: StepId
    label: str
    conditions: list[ConditionType] = field(default_factory=list)
    on_success_actions: list[ActionType] = field(default_factory=list)
    on_failure_actions: list[ActionType] = field(default_factory=list)

    def can_transition(self, context: dict) -> bool:
        if not self.conditions:
            return True
        return all(c.evaluate(context) for c in self.conditions)
