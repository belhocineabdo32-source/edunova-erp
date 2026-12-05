from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.group.events.group_created import GroupCreated
from app.domains.group.events.group_deleted import GroupDeleted
from app.domains.group.events.group_status_changed import GroupStatusChanged
from app.domains.group.events.group_updated import GroupUpdated
from app.domains.group.exceptions import (
    InvalidGroupConfigurationError,
    InvalidGroupStateError,
)
from app.domains.group.value_objects.group_status import GroupStatus
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.identifier import GroupId

# Ratified mutable attributes (ADR-030 §4 — details update surface).
_MUTABLE_DETAILS = frozenset(
    {
        "subject_id",
        "program_id",
        "level_id",
        "code",
        "name",
        "branch",
        "min_capacity",
        "max_capacity",
        "is_active",
        "book_package_id",
    }
)


@dataclass(kw_only=True)
class Group(AggregateRoot[GroupId]):
    """Production-anchored Group aggregate (ADR-030 §4) — 1:1 with the live
    ``groups`` table. No invented concepts: no occupancy, no tuition, no
    schedule/teacher assignments (finance/teaching BC territory)."""

    tenant_id: str
    subject_id: str
    # D2 optional academic depth: Program/Level are absent, never placeholders.
    program_id: str | None = None
    level_id: str | None = None
    # S4 (F-DP-03) — the logical book package this group assigns. It points
    # at ``book_packages.entity_id`` (the logical package), never at a
    # version: price resolution picks the version effective at contracting
    # time. ``None`` means the group assigns no package.
    book_package_id: str | None = None
    code: str
    name: str
    # RATIFIED identifier system: authoritative Educational Segment
    # (K/T/S/GA) used by the group-code contract; legacy_source_code
    # preserves a historical/source-system code separately.
    segment: str | None = None
    legacy_source_code: str | None = None
    branch: str | None = None
    min_capacity: int = 1
    max_capacity: int = 30
    status: GroupStatus = GroupStatus.PLANNING
    is_active: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def _validate_capacity(min_capacity: int, max_capacity: int) -> None:
        if min_capacity > max_capacity:
            raise InvalidGroupConfigurationError(
                f"min_capacity ({min_capacity}) cannot exceed "
                f"max_capacity ({max_capacity})"
            )

    @staticmethod
    def create(
        *,
        tenant_id: str,
        subject_id: str,
        code: str,
        name: str,
        program_id: str | None = None,
        level_id: str | None = None,
        book_package_id: str | None = None,
        segment: str | None = None,
        legacy_source_code: str | None = None,
        branch: str | None = None,
        min_capacity: int = 1,
        max_capacity: int = 30,
        group_id: GroupId | None = None,
    ) -> Group:
        Group._validate_capacity(min_capacity, max_capacity)
        group = Group(
            id=group_id or GroupId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            subject_id=subject_id,
            program_id=program_id,
            level_id=level_id,
            book_package_id=book_package_id,
            code=code,
            segment=segment,
            legacy_source_code=legacy_source_code,
            name=name,
            branch=branch,
            min_capacity=min_capacity,
            max_capacity=max_capacity,
            status=GroupStatus.PLANNING,
            is_active=True,
        )
        group.record_event(
            GroupCreated(
                aggregate_id=str(group.id),
                aggregate_type="Group",
                group_id=group.id,
                tenant_id=tenant_id,
                subject_id=subject_id,
                program_id=program_id,
                level_id=level_id,
                book_package_id=book_package_id,
                code=code,
                segment=segment,
                legacy_source_code=legacy_source_code,
                name=name,
                branch=branch,
                min_capacity=min_capacity,
                max_capacity=max_capacity,
                status=group.status.value,
            )
        )
        return group

    def transition(self, target: GroupStatus) -> None:
        """Matrix-gated status transition (ADR-030 §5). ARCHIVED is immutable;
        COMPLETED may only transition to ARCHIVED (ratified)."""
        if self.status is GroupStatus.ARCHIVED:
            raise InvalidGroupStateError(
                "Group is ARCHIVED (terminal) — no further transitions"
            )
        if not GroupStatus.can_transition_to(self.status, target):
            raise InvalidGroupStateError(
                f"Cannot transition from {self.status.value} to {target.value}"
            )
        if target == self.status:
            raise InvalidGroupStateError(
                f"Group is already {self.status.value}"
            )
        old = self.status
        self.status = target
        self._increment_version()
        self.record_event(
            GroupStatusChanged(
                aggregate_id=str(self.id),
                aggregate_type="Group",
                group_id=self.id,
                tenant_id=self.tenant_id,
                old_status=old.value,
                new_status=target.value,
            )
        )

    def apply_update(self, changes: dict[str, Any]) -> None:
        """Ratified detail updates (ADR-030 §5 — PUT parity surface). Status is
        handled by :meth:`transition` (lifecycle matrix), never here."""
        self._assert_not_terminal_for_write()
        unknown = set(changes) - _MUTABLE_DETAILS
        if unknown:
            raise InvalidGroupStateError(
                f"Unsupported group fields: {sorted(unknown)}"
            )
        if "min_capacity" in changes or "max_capacity" in changes:
            self._validate_capacity(
                changes.get("min_capacity", self.min_capacity),
                changes.get("max_capacity", self.max_capacity),
            )
        changed: dict[str, tuple[Any, Any]] = {}
        for field_name, new_value in changes.items():
            old_value = getattr(self, field_name)
            if old_value == new_value:
                continue
            setattr(self, field_name, new_value)
            changed[field_name] = (old_value, new_value)
        if changed:
            self._increment_version()
            self.record_event(
                GroupUpdated(
                    aggregate_id=str(self.id),
                    aggregate_type="Group",
                    group_id=self.id,
                    tenant_id=self.tenant_id,
                    changed=changed,
                )
            )

    def mark_deleted(self) -> None:
        """Delete flow (ADR-030 §5): only PLANNING groups are deletable."""
        if self.status is not GroupStatus.PLANNING:
            raise InvalidGroupStateError(
                "Only PLANNING groups can be deleted; "
                f"current status: {self.status.value}"
            )
        self._increment_version()
        self.record_event(
            GroupDeleted(
                aggregate_id=str(self.id),
                aggregate_type="Group",
                group_id=self.id,
                tenant_id=self.tenant_id,
            )
        )

    def _assert_not_terminal_for_write(self) -> None:
        if self.status is GroupStatus.ARCHIVED:
            raise InvalidGroupStateError(
                "Group is ARCHIVED (terminal) — no further changes"
            )
        if self.status is GroupStatus.COMPLETED:
            raise InvalidGroupStateError(
                "Group is COMPLETED (terminal) — no further changes"
            )
