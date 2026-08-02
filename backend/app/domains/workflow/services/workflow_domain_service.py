from __future__ import annotations

import uuid
from typing import Any

from app.domains.workflow.entities.workflow_definition import WorkflowDefinition
from app.domains.workflow.entities.workflow_execution import WorkflowExecution
from app.domains.workflow.entities.workflow_step import WorkflowStep
from app.domains.workflow.entities.workflow_transition import Transition
from app.domains.workflow.entities.workflow_version import WorkflowVersion
from app.domains.workflow.events.workflow_archived import WorkflowArchived
from app.domains.workflow.events.workflow_created import WorkflowCreated
from app.domains.workflow.events.workflow_published import WorkflowPublished
from app.domains.workflow.exceptions.invalid_workflow_definition import (
    InvalidWorkflowDefinitionError,
)
from app.domains.workflow.policies.workflow_policy import WorkflowPolicy
from app.domains.workflow.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)
from app.domains.workflow.repositories.workflow_repository import WorkflowRepository
from app.domains.workflow.services.workflow_engine import WorkflowEngine
from app.domains.workflow.value_objects.action_type import ActionType
from app.domains.workflow.value_objects.condition_type import ConditionType
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.step_name import StepName
from app.domains.workflow.value_objects.step_type import StepType
from app.domains.workflow.value_objects.transition_id import TransitionId
from app.domains.workflow.value_objects.workflow_name import WorkflowName
from app.domains.workflow.value_objects.workflow_version_number import (
    WorkflowVersionNumber,
)


class WorkflowDomainService:
    def __init__(
        self,
        workflow_repository: WorkflowRepository,
        execution_repository: WorkflowExecutionRepository,
        workflow_policy: WorkflowPolicy | None = None,
        engine: WorkflowEngine | None = None,
    ) -> None:
        self._workflow_repo = workflow_repository
        self._execution_repo = execution_repository
        self._workflow_policy = workflow_policy or WorkflowPolicy()
        self._engine = engine or WorkflowEngine()
        self._events: list[object] = []

    @property
    def events(self) -> list[object]:
        events = list(self._events)
        events.extend(self._engine.events)
        return events

    def clear_events(self) -> None:
        self._events.clear()
        self._engine.clear_events()

    def define_workflow(
        self,
        name: str,
        description: str,
        domain: str,
    ) -> WorkflowDefinition:
        workflow = WorkflowDefinition(
            id=str(uuid.uuid4()),
            name=WorkflowName(value=name),
            description=description,
            domain=domain,
        )
        self._workflow_repo.save(workflow)
        self._events.append(
            WorkflowCreated(
                aggregate_id=workflow.id,
                aggregate_type="WorkflowDefinition",
                workflow_id=workflow.id,
                name=workflow.name,
                domain=workflow.domain,
            )
        )
        return workflow

    def add_version(self, workflow: WorkflowDefinition) -> WorkflowVersion:
        if not self._workflow_policy.can_create_version(workflow):
            raise InvalidWorkflowDefinitionError(
                f"Cannot create version for workflow in status {workflow.status.value}"
            )
        next_number = self._workflow_policy.get_next_version_number(workflow)
        version = WorkflowVersion(
            id=str(uuid.uuid4()),
            version_number=WorkflowVersionNumber(value=next_number),
        )
        workflow.add_version(version)
        self._workflow_repo.save(workflow)
        return version

    def add_step(
        self,
        version: WorkflowVersion,
        name: str,
        step_type: StepType,
        order: int,
        configuration: dict[str, Any] | None = None,
        assigned_role: str | None = None,
    ) -> WorkflowStep:
        step = WorkflowStep(
            id=str(uuid.uuid4()),
            step_id=StepId.generate(),
            name=StepName(value=name),
            step_type=step_type,
            order=order,
            configuration=configuration or {},
            assigned_role=assigned_role,
        )
        version.add_step(step)
        return step

    def add_transition(
        self,
        version: WorkflowVersion,
        from_step_id: StepId,
        to_step_id: StepId,
        label: str,
        conditions: list[ConditionType] | None = None,
        on_success_actions: list[ActionType] | None = None,
        on_failure_actions: list[ActionType] | None = None,
    ) -> Transition:
        transition = Transition(
            transition_id=TransitionId.generate(),
            from_step_id=from_step_id,
            to_step_id=to_step_id,
            label=label,
            conditions=conditions or [],
            on_success_actions=on_success_actions or [],
            on_failure_actions=on_failure_actions or [],
        )
        version.add_transition(transition)
        return transition

    def publish_workflow(self, workflow: WorkflowDefinition) -> None:
        if not self._workflow_policy.can_publish(workflow):
            raise InvalidWorkflowDefinitionError(
                "Workflow does not meet publishing requirements"
            )
        active = workflow.get_active_version()
        if active:
            active.deprecate()
        latest = max(workflow.versions, key=lambda v: v.version_number)
        latest.activate()
        workflow.status = "published"  # type: ignore
        workflow._touch()
        self._workflow_repo.save(workflow)
        self._events.append(
            WorkflowPublished(
                aggregate_id=workflow.id,
                aggregate_type="WorkflowDefinition",
                workflow_id=workflow.id,
                version_number=latest.version_number,
            )
        )

    def archive_workflow(self, workflow: WorkflowDefinition) -> None:
        if not self._workflow_policy.can_archive(workflow):
            raise InvalidWorkflowDefinitionError("Workflow is already archived")
        workflow.archive()
        self._workflow_repo.save(workflow)
        self._events.append(
            WorkflowArchived(
                aggregate_id=workflow.id,
                aggregate_type="WorkflowDefinition",
                workflow_id=workflow.id,
            )
        )

    def assign_workflow(
        self,
        workflow: WorkflowDefinition,
        entity_id: str,
        entity_type: str,
    ) -> WorkflowExecution:
        execution = self._engine.assign(workflow, entity_id, entity_type)
        self._execution_repo.save(execution)
        return execution

    def get_published_workflow(self, domain: str) -> WorkflowDefinition | None:
        published = self._workflow_repo.get_published_by_domain(domain)
        if not published:
            return None
        return published[0]

    def get_workflow_by_id(self, workflow_id: str) -> WorkflowDefinition | None:
        return self._workflow_repo.get_by_id(workflow_id)

    def get_execution_by_id(self, execution_id: str) -> WorkflowExecution | None:
        return self._execution_repo.get_by_id(execution_id)

    def get_executions_for_entity(
        self, entity_id: str, entity_type: str
    ) -> list[WorkflowExecution]:
        return self._execution_repo.get_by_entity(entity_id, entity_type)
