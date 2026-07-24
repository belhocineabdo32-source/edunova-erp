from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.workflow.events.base_event import WorkflowDomainEvent
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.step_name import StepName


@dataclass(frozen=True)
class StepCompleted(WorkflowDomainEvent):
    execution_id: str
    step_id: StepId
    step_name: StepName
    decision: str | None = None
    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
