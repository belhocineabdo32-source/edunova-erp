from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import ClassVar


class WorkflowStep:
    LEAD_CREATED = "LEAD_CREATED"
    LEAD_CONTACTED = "LEAD_CONTACTED"
    ADMISSION_CREATED = "ADMISSION_CREATED"
    PLACEMENT_REQUESTED = "PLACEMENT_REQUESTED"
    PLACEMENT_COMPLETED = "PLACEMENT_COMPLETED"
    GROUP_ASSIGNED = "GROUP_ASSIGNED"
    WAITLISTED = "WAITLISTED"
    ENROLLMENT_COMPLETED = "ENROLLMENT_COMPLETED"
    ADMITTED = "ADMITTED"
    REJECTED = "REJECTED"

    _ordered: ClassVar[list[str]] = [
        LEAD_CREATED,
        LEAD_CONTACTED,
        ADMISSION_CREATED,
        PLACEMENT_REQUESTED,
        PLACEMENT_COMPLETED,
        GROUP_ASSIGNED,
        ENROLLMENT_COMPLETED,
        ADMITTED,
    ]


@dataclass
class AdmissionWorkflow:
    id: str
    admission_id: str
    school_id: str
    current_step: str = WorkflowStep.LEAD_CREATED
    completed_steps: list[str] = field(default_factory=list)
    is_completed: bool = False
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    created_by: str | None = None

    def advance(self, step: str) -> None:
        if self.is_completed:
            raise ValueError("Workflow is already completed")
        if step in self.completed_steps:
            raise ValueError(f"Step '{step}' has already been completed")
        self.completed_steps.append(step)
        self.current_step = step

    def complete(self) -> None:
        if self.is_completed:
            raise ValueError("Workflow is already completed")
        self.is_completed = True
        self.completed_at = datetime.now(UTC)
