from __future__ import annotations

from dataclasses import dataclass

from app.domains.workflow.events.base_event import WorkflowDomainEvent
from app.domains.workflow.value_objects.workflow_name import WorkflowName


@dataclass(frozen=True, kw_only=True)
class WorkflowCreated(WorkflowDomainEvent):
    workflow_id: str
    name: WorkflowName
    domain: str
