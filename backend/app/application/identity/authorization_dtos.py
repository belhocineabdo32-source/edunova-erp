from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class EffectivePermissionsDTO:
    """Effective permission snapshot for a (user, tenant) — strings only.

    PermissionCodes are serialized to ``str`` at this boundary; the domain stays
    typed (``frozenset[PermissionCode]``).
    """

    user_id: str
    tenant_id: str | None
    permissions: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PermissionCheckDTO:
    """Outcome of a single permission check — primitives only."""

    code: str
    allowed: bool
    tenant_id: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class TenantMembershipDTO:
    """A tenant the user belongs to, with the roles held there."""

    tenant_id: str
    role_ids: list[str] = field(default_factory=list)
    role_names: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SwitchTenantResultDTO:
    """Fresh access token after a tenant switch (ADR-027 §7/C).

    No new session is created; ``sid`` from the previous token is carried
    forward so the switched token still supports logout (ADR-027 §8).
    """

    access_token: str
    token_type: str = "bearer"
    expires_in: int = 0
    tenant_id: str | None = None
    roles: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)
