from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.shared import AggregateRoot
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.workflow.entities.workflow_version import WorkflowVersion
from app.domains.workflow.value_objects.workflow_name import WorkflowName
from app.domains.workflow.value_objects.workflow_status import WorkflowStatus


@dataclass(kw_only=True)
class WorkflowDefinition(AggregateRoot[str]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    name: WorkflowName
    description: str
    domain: str
    versions: list[WorkflowVersion] = field(default_factory=list)
    status: WorkflowStatus = WorkflowStatus.DRAFT
    audit_info: AuditInfo | None = None

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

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
        self._increment_version()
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
        self._increment_version()
        self._touch()

    def archive(self) -> None:
        self.status = WorkflowStatus.ARCHIVED
        active = self.get_active_version()
        if active:
            active.deprecate()
        self._increment_version()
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
        now = datetime.now(timezone.utc)
        if self.audit_info is None:
            self.audit_info = AuditInfo(created_at=now, updated_at=now)
        else:
            self.audit_info = self.audit_info.touch(updated_at=now)
