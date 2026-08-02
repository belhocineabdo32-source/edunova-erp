from __future__ import annotations

from dataclasses import dataclass

from app.domains.workflow.events.base_event import WorkflowDomainEvent
from app.domains.workflow.value_objects.workflow_version_number import (
    WorkflowVersionNumber,
)


@dataclass(frozen=True, kw_only=True)
class WorkflowCancelled(WorkflowDomainEvent):
    workflow_id: str
    version_number: WorkflowVersionNumber
    execution_id: str
    reason: str | None = None
