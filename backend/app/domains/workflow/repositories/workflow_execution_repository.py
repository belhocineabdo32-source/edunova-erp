from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.workflow.entities.workflow_execution import WorkflowExecution
from app.domains.workflow.value_objects.workflow_id import WorkflowId


class WorkflowExecutionRepository(ABC):
    @abstractmethod
    def save(self, execution: WorkflowExecution) -> None: ...

    @abstractmethod
    def get_by_id(self, execution_id: str) -> WorkflowExecution | None: ...

    @abstractmethod
    def get_by_workflow_id(
        self, workflow_id: WorkflowId
    ) -> list[WorkflowExecution]: ...

    @abstractmethod
    def get_by_entity(
        self, entity_id: str, entity_type: str
    ) -> list[WorkflowExecution]: ...
