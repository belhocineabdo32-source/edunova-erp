from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.workflow.events.base_event import WorkflowDomainEvent
from app.domains.workflow.value_objects.workflow_id import WorkflowId
from app.domains.workflow.value_objects.workflow_name import WorkflowName


@dataclass(frozen=True)
class WorkflowCreated(WorkflowDomainEvent):
    workflow_id: WorkflowId
    name: WorkflowName
    domain: str
    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
