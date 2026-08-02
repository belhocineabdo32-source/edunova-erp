from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.identity.exceptions.identity_exceptions import (
    DuplicatePermissionError,
    PermissionNotFoundError,
    SystemRoleProtectedError,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.guard import Guard
from app.domains.shared.identifier import RoleId


@dataclass(kw_only=True)
class Role(AggregateRoot[RoleId]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    name: str
    tenant_id: str | None = None
    description: str | None = None
    is_system: bool = False
    permissions: list[PermissionCode] = field(default_factory=list)
    audit_info: AuditInfo

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(
        name: str,
        tenant_id: str | None = None,
        description: str | None = None,
        is_system: bool = False,
        audit_info: AuditInfo | None = None,
        role_id: RoleId | None = None,
        now: datetime | None = None,
    ) -> Role:
        Guard.against_empty(name, "Role.name")
        now = now or datetime.now(timezone.utc)
        return Role(
            id=role_id or RoleId(str(uuid.uuid4())),
            name=name,
            tenant_id=tenant_id,
            description=description,
            is_system=is_system,
            audit_info=audit_info or AuditInfo(created_at=now),
        )

    def add_permission(self, code: PermissionCode) -> None:
        Guard.against_null(code, "code")
        if self.has_permission(code):
            raise DuplicatePermissionError(str(code))
        self.permissions.append(code)
        self._increment_version()

    def remove_permission(self, code: PermissionCode) -> None:
        if not self.has_permission(code):
            raise PermissionNotFoundError(str(code))
        self.permissions = [p for p in self.permissions if p != code]
        self._increment_version()

    def has_permission(self, code: PermissionCode) -> bool:
        return any(p == code for p in self.permissions)

    def rename(self, name: str) -> None:
        Guard.against_empty(name, "Role.name")
        if self.is_system:
            raise SystemRoleProtectedError(self.name)
        self.name = name
        self._increment_version()

    def delete(self) -> None:
        if self.is_system:
            raise SystemRoleProtectedError(self.name)
        self._increment_version()
