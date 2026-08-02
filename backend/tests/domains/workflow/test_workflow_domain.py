from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.workflow.entities.workflow_definition import WorkflowDefinition
from app.domains.workflow.entities.workflow_step import WorkflowStep
from app.domains.workflow.entities.workflow_version import WorkflowVersion
from app.domains.workflow.repositories.workflow_repository import WorkflowRepository
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.step_name import StepName
from app.domains.workflow.value_objects.step_type import StepType
from app.domains.workflow.value_objects.workflow_name import WorkflowName
from app.domains.workflow.value_objects.workflow_status import WorkflowStatus
from app.domains.workflow.value_objects.workflow_version_number import (
    WorkflowVersionNumber,
)


def make_step(order: int, step_id: StepId | None = None) -> WorkflowStep:
    return WorkflowStep(
        id=str(step_id or StepId.generate()),
        step_id=step_id or StepId.generate(),
        name=StepName(value=f"Step {order}"),
        step_type=StepType.FORM,
        order=order,
    )


def make_version(version_number: int, steps: list[WorkflowStep] | None = None) -> WorkflowVersion:
    return WorkflowVersion(
        id=f"version-{version_number}",
        version_number=WorkflowVersionNumber(value=version_number),
        steps=steps or [make_step(1)],
    )


def make_workflow(versions: list[WorkflowVersion] | None = None) -> WorkflowDefinition:
    return WorkflowDefinition(
        id="workflow-1",
        name=WorkflowName(value="Enrollment Workflow"),
        description="Handles enrollment requests",
        domain="enrollment",
        versions=versions or [],
    )


class TestWorkflowDefinitionVersioning:
    def test_initial_version_is_one(self) -> None:
        workflow = make_workflow()
        assert workflow.version == 1

    def test_version_property_is_int(self) -> None:
        workflow = make_workflow()
        assert isinstance(workflow.version, int)

    def test_version_delegates_to_concurrency_token(self) -> None:
        workflow = make_workflow()
        assert workflow.version == workflow._concurrency_token.version

    def test_default_token_is_initial(self) -> None:
        workflow = make_workflow()
        assert workflow._concurrency_token == ConcurrencyToken.initial()

    def test_add_version_increments_version(self) -> None:
        workflow = make_workflow()
        workflow.add_version(make_version(1))
        assert workflow.version == 2

    def test_publish_increments_version(self) -> None:
        workflow = make_workflow([make_version(1)])
        workflow.publish()
        assert workflow.version == 2

    def test_archive_increments_version(self) -> None:
        workflow = make_workflow()
        workflow.archive()
        assert workflow.version == 2

    def test_multiple_mutations_increment_sequentially(self) -> None:
        workflow = make_workflow()
        workflow.add_version(make_version(1))
        workflow.add_version(make_version(2))
        workflow.publish()
        workflow.archive()
        assert workflow.version == 5

    def test_increment_preserves_base_token(self) -> None:
        workflow = make_workflow()
        workflow.add_version(make_version(1))
        workflow.add_version(make_version(2))
        assert workflow._base_token == ConcurrencyToken.initial()

    def test_failed_duplicate_add_does_not_increment(self) -> None:
        workflow = make_workflow([make_version(1)])
        with pytest.raises(ValueError):
            workflow.add_version(make_version(1))
        assert workflow.version == 1

    def test_concurrency_token_is_frozen(self) -> None:
        workflow = make_workflow()
        token = workflow._concurrency_token
        with pytest.raises(FrozenInstanceError):
            token.version = 5  # type: ignore[misc]

    def test_optimistic_lock_baseline_after_hydration(self) -> None:
        workflow = make_workflow()
        object.__setattr__(
            workflow, "_concurrency_token", ConcurrencyToken(version=7)
        )
        object.__setattr__(
            workflow, "_base_token", ConcurrencyToken(version=7)
        )
        assert workflow.version == 7
        workflow.archive()
        assert workflow.version == 8
        assert workflow._base_token == ConcurrencyToken(version=7)


class TestWorkflowDefinitionBehavior:
    def test_add_version_appends(self) -> None:
        workflow = make_workflow()
        version = make_version(1)
        workflow.add_version(version)
        assert len(workflow.versions) == 1
        assert workflow.versions[0] is version

    def test_duplicate_version_raises_value_error(self) -> None:
        workflow = make_workflow([make_version(1)])
        with pytest.raises(ValueError, match="already exists"):
            workflow.add_version(make_version(1))

    def test_publish_without_versions_raises_value_error(self) -> None:
        workflow = make_workflow()
        with pytest.raises(ValueError, match="no versions"):
            workflow.publish()

    def test_publish_archived_raises_value_error(self) -> None:
        workflow = make_workflow()
        workflow.archive()
        with pytest.raises(ValueError, match="archived"):
            workflow.publish()

    def test_publish_activates_latest_and_deprecates_active(self) -> None:
        v1 = make_version(1)
        v2 = make_version(2)
        workflow = make_workflow([v1, v2])
        workflow.publish()
        assert workflow.status == WorkflowStatus.PUBLISHED
        assert workflow.get_active_version() is v2
        assert v1.is_active is False
        assert v2.is_active is True
        assert v2.published_at is not None

    def test_get_active_version_returns_none_when_unpublished(self) -> None:
        workflow = make_workflow([make_version(1)])
        assert workflow.get_active_version() is None

    def test_get_version_by_number(self) -> None:
        v1 = make_version(1)
        workflow = make_workflow([v1])
        assert workflow.get_version(1) is v1
        assert workflow.get_version(99) is None

    def test_archive_deprecates_active_version(self) -> None:
        v1 = make_version(1)
        workflow = make_workflow([v1])
        workflow.publish()
        workflow.archive()
        assert workflow.status == WorkflowStatus.ARCHIVED
        assert workflow.get_active_version() is None

    def test_audit_info_touched_on_mutation(self) -> None:
        workflow = make_workflow()
        workflow.add_version(make_version(1))
        assert workflow.audit_info is not None
        assert workflow.audit_info.updated_at is not None


class TestWorkflowRepositoryInterface:
    def test_repository_is_abstract(self) -> None:
        assert isinstance(WorkflowRepository, type)
        with pytest.raises(TypeError):
            WorkflowRepository()  # type: ignore[abstract]

    def test_repository_declares_abstract_methods(self) -> None:
        abstract = set(WorkflowRepository.__abstractmethods__)
        assert {"save", "get_by_id", "get_by_domain", "get_published_by_domain", "delete"} <= abstract

    def test_repository_inherits_base_contract(self) -> None:
        assert issubclass(WorkflowRepository, object)
        abstract = WorkflowRepository.__abstractmethods__
        assert {"add", "remove", "exists", "get"} <= abstract
