from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.domains.shared import Entity
from app.domains.workflow.value_objects.execution_status import StepExecutionStatus
from app.domains.workflow.value_objects.step_id import StepId


@dataclass(kw_only=True)
class WorkflowExecutionStep(Entity[str]):
    execution_id: str
    step_id: StepId
    status: StepExecutionStatus = StepExecutionStatus.PENDING
    entered_at: datetime | None = None
    exited_at: datetime | None = None
    performed_by: str | None = None
    decision: str | None = None
    notes: str | None = None
    data: dict[str, Any] | None = field(default_factory=dict)

    def start(self) -> None:
        self.status = StepExecutionStatus.IN_PROGRESS
        self.entered_at = datetime.now(timezone.utc)

    def complete(
        self,
        decision: str | None = None,
        notes: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> None:
        self.status = StepExecutionStatus.COMPLETED
        self.exited_at = datetime.now(timezone.utc)
        if decision is not None:
            self.decision = decision
        if notes is not None:
            self.notes = notes
        if data is not None:
            self.data = data

    def skip(self) -> None:
        self.status = StepExecutionStatus.SKIPPED
        self.exited_at = datetime.now(timezone.utc)

    def fail(self) -> None:
        self.status = StepExecutionStatus.FAILED
        self.exited_at = datetime.now(timezone.utc)
