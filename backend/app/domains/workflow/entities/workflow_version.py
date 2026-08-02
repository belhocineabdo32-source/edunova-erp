from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.shared import Entity
from app.domains.workflow.entities.workflow_step import WorkflowStep
from app.domains.workflow.entities.workflow_transition import Transition
from app.domains.workflow.value_objects.workflow_version_number import (
    WorkflowVersionNumber,
)


@dataclass(kw_only=True)
class WorkflowVersion(Entity[str]):
    version_number: WorkflowVersionNumber
    steps: list[WorkflowStep] = field(default_factory=list)
    transitions: list[Transition] = field(default_factory=list)
    is_active: bool = False
    published_at: datetime | None = None

    def add_step(self, step: WorkflowStep) -> None:
        existing = [s for s in self.steps if s.step_id == step.step_id]
        if existing:
            raise ValueError(f"Step {step.step_id} already exists in this version")
        self.steps.append(step)
        self.steps.sort(key=lambda s: s.order)

    def add_transition(self, transition: Transition) -> None:
        existing = [
            t for t in self.transitions if t.transition_id == transition.transition_id
        ]
        if existing:
            raise ValueError(
                f"Transition {transition.transition_id} already exists in this version"
            )
        from_exists = any(s.step_id == transition.from_step_id for s in self.steps)
        to_exists = any(s.step_id == transition.to_step_id for s in self.steps)
        if not from_exists:
            raise ValueError(
                f"Transition references unknown from_step {transition.from_step_id}"
            )
        if not to_exists:
            raise ValueError(
                f"Transition references unknown to_step {transition.to_step_id}"
            )
        self.transitions.append(transition)

    def activate(self) -> None:
        self.is_active = True
        self.published_at = datetime.now(timezone.utc)

    def deprecate(self) -> None:
        self.is_active = False

    def get_step(self, step_id: object) -> WorkflowStep | None:
        for s in self.steps:
            if s.step_id == step_id:
                return s
        return None

    def get_transitions_from(self, step_id: object) -> list[Transition]:
        return [t for t in self.transitions if t.from_step_id == step_id]
