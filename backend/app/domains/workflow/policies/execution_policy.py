from __future__ import annotations

from app.domains.workflow.entities.workflow_execution import WorkflowExecution
from app.domains.workflow.value_objects.execution_status import ExecutionStatus


class ExecutionPolicy:
    @staticmethod
    def can_start(execution: WorkflowExecution) -> bool:
        return execution.status == ExecutionStatus.PENDING

    @staticmethod
    def can_advance(execution: WorkflowExecution) -> bool:
        return execution.status == ExecutionStatus.RUNNING

    @staticmethod
    def can_complete(execution: WorkflowExecution) -> bool:
        return execution.status == ExecutionStatus.RUNNING

    @staticmethod
    def can_cancel(execution: WorkflowExecution) -> bool:
        return execution.status not in (
            ExecutionStatus.COMPLETED,
            ExecutionStatus.FAILED,
        )

    @staticmethod
    def can_fail(execution: WorkflowExecution) -> bool:
        return execution.status not in (
            ExecutionStatus.COMPLETED,
            ExecutionStatus.CANCELLED,
        )
