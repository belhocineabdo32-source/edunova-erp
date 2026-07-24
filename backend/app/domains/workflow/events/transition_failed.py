from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.workflow.events.base_event import WorkflowDomainEvent
from app.domains.workflow.value_objects.step_id import StepId
from app.domains.workflow.value_objects.transition_id import TransitionId


@dataclass(frozen=True)
class TransitionFailed(WorkflowDomainEvent):
    execution_id: str
    transition_id: TransitionId
    from_step_id: StepId
    to_step_id: StepId
    reason: str
    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
