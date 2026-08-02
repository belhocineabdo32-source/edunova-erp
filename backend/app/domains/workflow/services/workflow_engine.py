from __future__ import annotations

from typing import Any

from app.domains.workflow.entities.workflow_definition import WorkflowDefinition
from app.domains.workflow.entities.workflow_execution import WorkflowExecution
from app.domains.workflow.entities.workflow_transition import Transition
from app.domains.workflow.entities.workflow_version import WorkflowVersion
from app.domains.workflow.events.step_completed import StepCompleted
from app.domains.workflow.events.step_started import StepStarted
from app.domains.workflow.events.transition_failed import TransitionFailed
from app.domains.workflow.events.transition_succeeded import TransitionSucceeded
from app.domains.workflow.events.workflow_assigned import WorkflowAssigned
from app.domains.workflow.events.workflow_completed import WorkflowCompleted
from app.domains.workflow.events.workflow_started import WorkflowStarted
from app.domains.workflow.exceptions.invalid_transition import InvalidTransitionError
from app.domains.workflow.exceptions.workflow_not_published import (
    WorkflowNotPublishedError,
)
from app.domains.workflow.policies.execution_policy import ExecutionPolicy
from app.domains.workflow.policies.transition_policy import TransitionPolicy
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.transition_id import TransitionId


class WorkflowEngine:
    def __init__(
        self,
        transition_policy: TransitionPolicy | None = None,
        execution_policy: ExecutionPolicy | None = None,
    ) -> None:
        self._transition_policy = transition_policy or TransitionPolicy()
        self._execution_policy = execution_policy or ExecutionPolicy()
        self._events: list[object] = []

    @property
    def events(self) -> list[object]:
        return list(self._events)

    def clear_events(self) -> None:
        self._events.clear()

    def assign(
        self,
        workflow: WorkflowDefinition,
        entity_id: str,
        entity_type: str,
    ) -> WorkflowExecution:
        active_version = workflow.get_active_version()
        if not active_version:
            raise WorkflowNotPublishedError(
                f"Workflow '{workflow.name}' has no published version"
            )
        execution = WorkflowExecution(
            id=f"{entity_type}_{entity_id}_{workflow.id}",
            workflow_definition_id=workflow.id,
            version_number=active_version.version_number,
            entity_id=entity_id,
            entity_type=entity_type,
        )
        self._events.append(
            WorkflowAssigned(
                aggregate_id=execution.id,
                aggregate_type="WorkflowExecution",
                workflow_id=workflow.id,
                version_number=active_version.version_number,
                execution_id=execution.id,
                entity_id=entity_id,
                entity_type=entity_type,
            )
        )
        return execution

    def start(
        self,
        execution: WorkflowExecution,
        version: WorkflowVersion,
        initial_step_id: StepId,
        context: dict[str, Any] | None = None,
    ) -> None:
        if not self._execution_policy.can_start(execution):
            raise InvalidTransitionError(
                f"Cannot start execution in status {execution.status.value}"
            )
        execution.start()
        if context:
            execution.context.update(context)

        step = version.get_step(initial_step_id)
        if not step:
            raise InvalidTransitionError(
                f"Initial step {initial_step_id} not found in version"
            )

        execution.advance(
            step_id=initial_step_id,
            data=context,
        )

        self._events.append(
            WorkflowStarted(
                aggregate_id=execution.id,
                aggregate_type="WorkflowExecution",
                workflow_id=execution.workflow_definition_id,
                version_number=execution.version_number,
                execution_id=execution.id,
            )
        )
        self._events.append(
            StepStarted(
                aggregate_id=execution.id,
                aggregate_type="WorkflowExecution",
                execution_id=execution.id,
                step_id=initial_step_id,
                step_name=step.name,
            )
        )

    def advance(
        self,
        execution: WorkflowExecution,
        version: WorkflowVersion,
        to_step_id: StepId,
        performed_by: str | None = None,
        decision: str | None = None,
        notes: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> None:
        if not self._execution_policy.can_advance(execution):
            raise InvalidTransitionError(
                f"Cannot advance execution in status {execution.status.value}"
            )
        if not execution.current_step_id:
            raise InvalidTransitionError("Execution has no current step")

        can, reason = self._transition_policy.can_transition(
            version,
            execution.current_step_id,
            to_step_id,
            execution.context,
        )
        transitions = version.get_transitions_from(execution.current_step_id)
        matching_transition: Transition | None = None
        for t in transitions:
            if t.to_step_id == to_step_id and t.can_transition(execution.context):
                matching_transition = t
                break

        if not can:
            tid = matching_transition.transition_id if matching_transition else TransitionId.generate()
            self._events.append(
                TransitionFailed(
                    aggregate_id=execution.id,
                    aggregate_type="WorkflowExecution",
                    execution_id=execution.id,
                    transition_id=tid,
                    from_step_id=execution.current_step_id,
                    to_step_id=to_step_id,
                    reason=reason,
                )
            )
            raise InvalidTransitionError(reason)

        current_step = version.get_step(execution.current_step_id)
        if current_step:
            self._events.append(
                StepCompleted(
                    aggregate_id=execution.id,
                    aggregate_type="WorkflowExecution",
                    execution_id=execution.id,
                    step_id=execution.current_step_id,
                    step_name=current_step.name,
                    decision=decision,
                )
            )

        to_step = version.get_step(to_step_id)
        if not to_step:
            raise InvalidTransitionError(
                f"Target step {to_step_id} not found in version"
            )

        execution.advance(
            step_id=to_step_id,
            performed_by=performed_by,
            decision=decision,
            notes=notes,
            data=data,
        )

        tid = matching_transition.transition_id if matching_transition else TransitionId.generate()
        self._events.append(
            TransitionSucceeded(
                aggregate_id=execution.id,
                aggregate_type="WorkflowExecution",
                execution_id=execution.id,
                transition_id=tid,
                from_step_id=current_step.step_id if current_step else execution.current_step_id,
                to_step_id=to_step_id,
            )
        )
        self._events.append(
            StepStarted(
                aggregate_id=execution.id,
                aggregate_type="WorkflowExecution",
                execution_id=execution.id,
                step_id=to_step_id,
                step_name=to_step.name,
            )
        )

    def complete(
        self,
        execution: WorkflowExecution,
        version: WorkflowVersion,
    ) -> None:
        if not self._execution_policy.can_complete(execution):
            raise InvalidTransitionError(
                f"Cannot complete execution in status {execution.status.value}"
            )
        if execution.current_step_id:
            current_step = version.get_step(execution.current_step_id)
            if current_step:
                self._events.append(
                    StepCompleted(
                        aggregate_id=execution.id,
                        aggregate_type="WorkflowExecution",
                        execution_id=execution.id,
                        step_id=execution.current_step_id,
                        step_name=current_step.name,
                    )
                )

        execution.complete()

        self._events.append(
            WorkflowCompleted(
                aggregate_id=execution.id,
                aggregate_type="WorkflowExecution",
                workflow_id=execution.workflow_definition_id,
                version_number=execution.version_number,
                execution_id=execution.id,
            )
        )

    def cancel(
        self,
        execution: WorkflowExecution,
        reason: str | None = None,
    ) -> None:
        if not self._execution_policy.can_cancel(execution):
            raise InvalidTransitionError(
                f"Cannot cancel execution in status {execution.status.value}"
            )
        execution.cancel()

    def fail(
        self,
        execution: WorkflowExecution,
    ) -> None:
        if not self._execution_policy.can_fail(execution):
            raise InvalidTransitionError(
                f"Cannot fail execution in status {execution.status.value}"
            )
        execution.fail()
