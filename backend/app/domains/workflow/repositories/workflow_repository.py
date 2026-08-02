from __future__ import annotations

from abc import abstractmethod

from app.domains.shared import IReadRepository, Repository
from app.domains.workflow.entities.workflow_definition import WorkflowDefinition


class WorkflowRepository(
    Repository["WorkflowDefinition"], IReadRepository[WorkflowDefinition, str]
):
    @abstractmethod
    def save(self, workflow: WorkflowDefinition) -> None: ...

    @abstractmethod
    def get_by_id(self, workflow_id: str) -> WorkflowDefinition | None: ...

    @abstractmethod
    def exists_by_id(self, id: str) -> bool: ...

    @abstractmethod
    def get_by_domain(self, domain: str) -> list[WorkflowDefinition]: ...

    @abstractmethod
    def get_published_by_domain(self, domain: str) -> list[WorkflowDefinition]: ...

    @abstractmethod
    def delete(self, workflow_id: str) -> None: ...
