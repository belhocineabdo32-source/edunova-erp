from __future__ import annotations

from app.domains.workflow.entities.workflow_version import WorkflowVersion
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.transition_id import TransitionId


class TransitionPolicy:
    @staticmethod
    def can_transition(
        version: WorkflowVersion,
        from_step_id: StepId,
        to_step_id: StepId,
        context: dict,
    ) -> tuple[bool, str]:
        step = version.get_step(from_step_id)
        if not step:
            return False, f"Step {from_step_id} not found in version"
        transitions = version.get_transitions_from(from_step_id)
        matching = [t for t in transitions if t.to_step_id == to_step_id]
        if not matching:
            return (
                False,
                f"No transition from {from_step_id} to {to_step_id}",
            )
        for transition in matching:
            if transition.can_transition(context):
                return True, ""
        return (
            False,
            (
                f"No valid transition from {from_step_id} to {to_step_id}"
                f" based on current context"
            ),
        )

    @staticmethod
    def get_available_transitions(
        version: WorkflowVersion,
        from_step_id: StepId,
        context: dict,
    ) -> list[tuple[TransitionId, str]]:
        transitions = version.get_transitions_from(from_step_id)
        available: list[tuple[TransitionId, str]] = []
        for t in transitions:
            if t.can_transition(context):
                available.append((t.transition_id, t.label))
        return available
