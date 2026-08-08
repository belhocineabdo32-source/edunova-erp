from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from app.domains.shared.current_user import (
    AnonymousIdentity,
    ICurrentUser,
    SystemIdentity,
)
from app.domains.shared.identifier import PersonId, RoleId, UserId


def _str_or_none(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _str_set(value: object) -> frozenset[str]:
    if not isinstance(value, (list, tuple, set, frozenset)):
        return frozenset()
    return frozenset(str(item) for item in value)


@dataclass(frozen=True)
class InfrastructureCurrentUser(ICurrentUser):
    """Concrete ICurrentUser for the infrastructure layer.

    Constructed from framework-form identity (strings/claims as provided by
    the HTTP/JWT/CLI adapter) and maps that framework identity to the
    domain's typed identifiers (UserId, PersonId, RoleId) at the boundary.
    The framework identity → UserId mapping lives exclusively here.
    """

    _user_id: str | None = None
    _person_id: str | None = None
    _username: str | None = None
    _roles: frozenset[str] = frozenset()
    _permissions: frozenset[str] = frozenset()
    _tenant_id: str | None = None
    _is_authenticated: bool = False
    _is_system: bool = False
    _raw_token: str | None = None  # Store raw access token for logout

    @property
    def user_id(self) -> UserId | None:
        if not self._user_id:
            return None
        return UserId(self._user_id)

    @property
    def person_id(self) -> PersonId | None:
        if not self._person_id:
            return None
        return PersonId(self._person_id)

    @property
    def username(self) -> str | None:
        return self._username

    @property
    def roles(self) -> frozenset[RoleId]:
        return frozenset(RoleId(role) for role in self._roles)

    @property
    def role_names(self) -> frozenset[str]:
        """Raw role-name claims (TECH-003 snapshot view, ADR-027 §4).

        The access token carries role NAMES (plus the permission snapshot) so
        token-only policy evaluation needs no Identity lookups; ``roles``
        keeps the typed-RoleId view for legacy comparisons.
        """
        return self._roles

    @property
    def permissions(self) -> frozenset[str]:
        return self._permissions

    @property
    def tenant_id(self) -> str | None:
        return self._tenant_id

    @property
    def is_authenticated(self) -> bool:
        return self._is_authenticated

    @property
    def is_system(self) -> bool:
        return self._is_system

    @property
    def raw_token(self) -> str | None:
        """Return the raw access token for session revocation."""
        return self._raw_token

    def has_permission(self, permission: str) -> bool:
        if self._is_system:
            return True
        return permission in self._permissions

    def has_role(self, role: str) -> bool:
        return role in self._roles

    @classmethod
    def anonymous(cls) -> AnonymousIdentity:
        """Unauthenticated identity (shared-kernel default implementation)."""
        return AnonymousIdentity()

    @classmethod
    def system(cls) -> SystemIdentity:
        """System/background identity (shared-kernel implementation)."""
        return SystemIdentity()

    @classmethod
    def from_claims(cls, claims: Mapping[str, object], raw_token: str | None = None) -> ICurrentUser:
        """Map framework identity claims (JWT/request context) to ICurrentUser.

        Returns the anonymous identity when the claims carry no subject;
        otherwise an authenticated InfrastructureCurrentUser with the
        framework identity mapped to typed domain identifiers.

        Args:
            claims: JWT claims or similar identity mapping
            raw_token: Optional raw access token for session revocation
        """
        user_id = claims.get("sub") or claims.get("user_id")
        if user_id is None:
            return cls.anonymous()
        return cls(
            _user_id=str(user_id),
            _person_id=_str_or_none(claims.get("person_id")),
            _username=_str_or_none(claims.get("username")),
            _roles=_str_set(claims.get("roles")),
            _permissions=_str_set(claims.get("permissions")),
            _tenant_id=_str_or_none(claims.get("tenant_id")),
            _is_authenticated=True,
            _raw_token=raw_token,
        )
