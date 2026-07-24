from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.workflow.events.base_event import WorkflowDomainEvent
from app.domains.workflow.value_objects.workflow_id import WorkflowId
from app.domains.workflow.value_objects.workflow_version_number import WorkflowVersionNumber


@dataclass(frozen=True)
class WorkflowAssigned(WorkflowDomainEvent):
    workflow_id: WorkflowId
    version_number: WorkflowVersionNumber
    execution_id: str
    entity_id: str
    entity_type: str
    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
