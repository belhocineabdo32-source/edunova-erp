from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.workflow.entities.workflow_definition import WorkflowDefinition
from app.domains.workflow.value_objects.workflow_id import WorkflowId


class WorkflowRepository(ABC):
    @abstractmethod
    def save(self, workflow: WorkflowDefinition) -> None: ...

    @abstractmethod
    def get_by_id(self, workflow_id: WorkflowId) -> WorkflowDefinition | None: ...

    @abstractmethod
    def get_by_domain(self, domain: str) -> list[WorkflowDefinition]: ...

    @abstractmethod
    def get_published_by_domain(self, domain: str) -> list[WorkflowDefinition]: ...

    @abstractmethod
    def delete(self, workflow_id: WorkflowId) -> None: ...
