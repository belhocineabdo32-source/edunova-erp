from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domains.shared.identifier import PersonId, RoleId, UserId


class ICurrentUser(ABC):
    @property
    @abstractmethod
    def user_id(self) -> UserId | None: ...

    @property
    @abstractmethod
    def person_id(self) -> PersonId | None: ...

    @property
    @abstractmethod
    def username(self) -> str | None: ...

    @property
    @abstractmethod
    def roles(self) -> frozenset[RoleId]: ...

    @property
    @abstractmethod
    def permissions(self) -> frozenset[str]: ...

    @property
    @abstractmethod
    def tenant_id(self) -> str | None: ...

    @property
    @abstractmethod
    def is_authenticated(self) -> bool: ...

    @property
    @abstractmethod
    def is_system(self) -> bool: ...

    @abstractmethod
    def has_permission(self, permission: str) -> bool: ...

    @abstractmethod
    def has_role(self, role: str) -> bool: ...


@dataclass(frozen=True)
class AnonymousIdentity(ICurrentUser):
    user_id: UserId | None = None
    person_id: PersonId | None = None
    username: str | None = None
    roles: frozenset[RoleId] = frozenset()
    permissions: frozenset[str] = frozenset()
    tenant_id: str | None = None
    is_authenticated: bool = False
    is_system: bool = False

    def has_permission(self, permission: str) -> bool:
        return False

    def has_role(self, role: str) -> bool:
        return False


@dataclass(frozen=True)
class SystemIdentity(ICurrentUser):
    user_id: UserId | None = None
    person_id: PersonId | None = None
    username: str | None = "system"
    roles: frozenset[RoleId] = frozenset()
    permissions: frozenset[str] = frozenset()
    tenant_id: str | None = None
    is_authenticated: bool = False
    is_system: bool = True

    def has_permission(self, permission: str) -> bool:
        return True

    def has_role(self, role: str) -> bool:
        return True
