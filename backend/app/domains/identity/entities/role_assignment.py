from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.identity.events.identity_events import RoleAssigned, RoleRevoked
from app.domains.identity.exceptions.identity_exceptions import (
    InvalidRoleAssignmentWindowError,
    RoleAssignmentAlreadyRevokedError,
)
from app.domains.identity.identifiers import RoleAssignmentId
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.guard import Guard
from app.domains.shared.identifier import RoleId, UserId


@dataclass(kw_only=True)
class RoleAssignment(AggregateRoot[RoleAssignmentId]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    user_id: UserId
    role_id: RoleId
    tenant_id: str | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    revoked_at: datetime | None = None
    audit_info: AuditInfo

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    def __post_init__(self) -> None:
        Guard.against_null(self.user_id, "user_id")
        Guard.against_null(self.role_id, "role_id")
        if self.valid_from and self.valid_until and self.valid_until <= self.valid_from:
            raise InvalidRoleAssignmentWindowError()

    @staticmethod
    def create(
        user_id: UserId,
        role_id: RoleId,
        tenant_id: str | None = None,
        valid_from: datetime | None = None,
        valid_until: datetime | None = None,
        audit_info: AuditInfo | None = None,
        assignment_id: RoleAssignmentId | None = None,
        now: datetime | None = None,
    ) -> RoleAssignment:
        now = now or datetime.now(timezone.utc)
        assignment = RoleAssignment(
            id=assignment_id or RoleAssignmentId(str(uuid.uuid4())),
            user_id=user_id,
            role_id=role_id,
            tenant_id=tenant_id,
            valid_from=valid_from,
            valid_until=valid_until,
            audit_info=audit_info or AuditInfo(created_at=now),
        )
        assignment.record_event(
            RoleAssigned(
                aggregate_id=str(assignment.id),
                aggregate_type="RoleAssignment",
                assignment_id=str(assignment.id),
                user_id=str(user_id),
                role_id=str(role_id),
            )
        )
        return assignment

    def revoke(self, at: datetime) -> None:
        if self.revoked_at is not None:
            raise RoleAssignmentAlreadyRevokedError(str(self.id))
        self.revoked_at = at
        self._increment_version()
        self.record_event(
            RoleRevoked(
                aggregate_id=str(self.id),
                aggregate_type="RoleAssignment",
                assignment_id=str(self.id),
                user_id=str(self.user_id),
                role_id=str(self.role_id),
            )
        )

    def is_active_at(self, at: datetime) -> bool:
        return not (
            self.revoked_at is not None
            or (self.valid_from is not None and at < self.valid_from)
            or (self.valid_until is not None and at > self.valid_until)
        )

    def is_expired_at(self, at: datetime) -> bool:
        return self.revoked_at is None and self.valid_until is not None and at > self.valid_until
