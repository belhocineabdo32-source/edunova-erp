from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.domains.shared import AggregateRoot
from app.domains.workflow.entities.workflow_execution_step import WorkflowExecutionStep
from app.domains.workflow.value_objects.execution_status import ExecutionStatus
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.workflow_version_number import (
    WorkflowVersionNumber,
)


@dataclass(kw_only=True)
class WorkflowExecution(AggregateRoot[str]):
    workflow_definition_id: str
    version_number: WorkflowVersionNumber
    status: ExecutionStatus = ExecutionStatus.PENDING
    current_step_id: StepId | None = None
    context: dict[str, Any] = field(default_factory=dict)
    entity_id: str | None = None
    entity_type: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    step_history: list[WorkflowExecutionStep] = field(default_factory=list)

    def start(self) -> None:
        if self.status != ExecutionStatus.PENDING:
            raise ValueError(f"Cannot start execution in status {self.status.value}")
        self.status = ExecutionStatus.RUNNING
        self.started_at = datetime.now(timezone.utc)

    def advance(
        self,
        step_id: StepId,
        performed_by: str | None = None,
        decision: str | None = None,
        notes: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> None:
        if self.status != ExecutionStatus.RUNNING:
            raise ValueError(f"Cannot advance execution in status {self.status.value}")
        if self.current_step_id:
            last = self._get_last_step(self.current_step_id)
            if last and last.status.value == "in_progress":
                last.complete(decision=decision, notes=notes, data=data)
        step_record = WorkflowExecutionStep(
            id=str(uuid.uuid4()),
            execution_id=self.id,
            step_id=step_id,
            performed_by=performed_by,
            decision=decision,
            notes=notes,
            data=data,
        )
        step_record.start()
        self.step_history.append(step_record)
        self.current_step_id = step_id
        if data:
            self.context.update(data)

    def complete(self) -> None:
        if self.status != ExecutionStatus.RUNNING:
            raise ValueError(f"Cannot complete execution in status {self.status.value}")
        self.status = ExecutionStatus.COMPLETED
        self.completed_at = datetime.now(timezone.utc)

    def cancel(self) -> None:
        if self.status in (ExecutionStatus.COMPLETED, ExecutionStatus.FAILED):
            raise ValueError(f"Cannot cancel execution in status {self.status.value}")
        self.status = ExecutionStatus.CANCELLED
        self.completed_at = datetime.now(timezone.utc)

    def fail(self) -> None:
        if self.status in (ExecutionStatus.COMPLETED, ExecutionStatus.CANCELLED):
            raise ValueError(f"Cannot fail execution in status {self.status.value}")
        self.status = ExecutionStatus.FAILED
        self.completed_at = datetime.now(timezone.utc)

    def record_step_execution(self, step: WorkflowExecutionStep) -> None:
        self.step_history.append(step)

    def get_current_step_record(self) -> WorkflowExecutionStep | None:
        if not self.current_step_id:
            return None
        return self._get_last_step(self.current_step_id)

    def _get_last_step(self, step_id: StepId) -> WorkflowExecutionStep | None:
        for step in reversed(self.step_history):
            if step.step_id == step_id:
                return step
        return None
