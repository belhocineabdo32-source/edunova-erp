from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.workflow.entities.workflow_version import WorkflowVersion
from app.domains.workflow.value_objects.workflow_id import WorkflowId
from app.domains.workflow.value_objects.workflow_name import WorkflowName
from app.domains.workflow.value_objects.workflow_status import WorkflowStatus


@dataclass
class WorkflowDefinition:
    id: WorkflowId
    name: WorkflowName
    description: str
    domain: str
    versions: list[WorkflowVersion] = field(default_factory=list)
    status: WorkflowStatus = WorkflowStatus.DRAFT
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def add_version(self, version: WorkflowVersion) -> None:
        existing = [
            v for v in self.versions if v.version_number == version.version_number
        ]
        if existing:
            raise ValueError(
                f"Version {version.version_number} already exists "
                f"for workflow '{self.name}'"
            )
        self.versions.append(version)
        self._touch()

    def publish(self) -> None:
        if self.status == WorkflowStatus.ARCHIVED:
            raise ValueError("Cannot publish an archived workflow")
        if not self.versions:
            raise ValueError("Cannot publish a workflow with no versions")
        active = self.get_active_version()
        if active:
            active.deprecate()
        latest = max(self.versions, key=lambda v: v.version_number)
        latest.activate()
        self.status = WorkflowStatus.PUBLISHED
        self._touch()

    def archive(self) -> None:
        self.status = WorkflowStatus.ARCHIVED
        active = self.get_active_version()
        if active:
            active.deprecate()
        self._touch()

    def get_active_version(self) -> WorkflowVersion | None:
        for v in self.versions:
            if v.is_active:
                return v
        return None

    def get_version(self, version_number: int) -> WorkflowVersion | None:
        for v in self.versions:
            if v.version_number.value == version_number:
                return v
        return None

    def _touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)
