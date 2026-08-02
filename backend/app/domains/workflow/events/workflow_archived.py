from __future__ import annotations

from dataclasses import dataclass

from app.domains.workflow.events.base_event import WorkflowDomainEvent


@dataclass(frozen=True, kw_only=True)
class WorkflowArchived(WorkflowDomainEvent):
    workflow_id: str
