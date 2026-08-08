from __future__ import annotations

import hashlib

from app.domains.identity.authorization import (
    EffectivePermissionProvider,
    RoleResolver,
)
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
)
from app.domains.shared.identifier import UserId


def snapshot_version(
    tenant_id: str | None,
    role_names: frozenset[str],
    permissions: frozenset[str],
) -> str:
    """Content-addressed snapshot version (TECH-003).

    Deterministic digest over (active tenant, sorted role names, sorted
    permission codes): identical snapshots yield identical versions and any
    membership/permission change flips the version. This lets consumers
    detect stale snapshots without a version counter or extra storage.
    """
    digest = hashlib.sha256()
    digest.update((tenant_id or "").encode("utf-8"))
    for name in sorted(role_names):
        digest.update(b"\x00")
        digest.update(name.encode("utf-8"))
    for code in sorted(permissions):
        digest.update(b"\x01")
        digest.update(code.encode("utf-8"))
    return digest.hexdigest()[:16]


class PermissionSnapshotService:
    """Builds per-(user, active tenant) permission snapshots (TECH-003 P2).

    The snapshot captures the tenant, the roles (ids + names), the effective
    permission set, and a content-addressed ``version``. It is generated at
    login and refresh (ADR-027 §9.1 default active tenant) and on tenant
    switch, then carried in the issued access-token claims. Request-path
    authorization then evaluates entirely from the snapshot (ADR-027 §10 —
    no Identity membership queries per request).

    Depends only on Identity abstractions (repositories / providers), so it
    lives in the Application layer.
    """

    def __init__(
        self,
        assignment_repository: IRoleAssignmentRepository,
        permission_provider: EffectivePermissionProvider,
        role_resolver: RoleResolver,
    ) -> None:
        self._assignments = assignment_repository
        self._provider = permission_provider
        self._roles = role_resolver

    def default_tenant_id(self, user_id: UserId) -> str | None:
        """Resolve the default active tenant (ADR-027 §9.1).

        Deterministic: the lexicographically-first tenant the user holds an
        active membership in (global/system-role assignments — ``tenant_id``
        IS NULL — never select a tenant). Returns ``None`` for users who only
        hold global roles, i.e. no tenant is selected at login.
        """
        assignments = self._assignments.list_active_by_user(user_id)
        tenants = sorted(
            {a.tenant_id for a in assignments if a.tenant_id is not None}
        )
        return tenants[0] if tenants else None

    def has_active_membership(self, user_id: UserId, tenant_id: str) -> bool:
        """True when the user still holds an active assignment in *tenant_id*.

        Global (system-role) assignments count as valid (the resolver treats
        them as spanning all tenants, ADR-027 §4).
        """
        return bool(
            self._assignments.list_active_by_user_and_tenant(user_id, tenant_id)
        )

    def build(
        self, user_id: UserId, tenant_id: str | None = None
    ) -> PermissionSnapshot:
        """Compute the snapshot for *user_id* within *tenant_id*."""
        role_ids = self._roles.resolve_role_ids(user_id, tenant_id)
        role_names = self._roles.resolve_role_names(user_id, tenant_id)
        permissions = self._provider.effective_permissions(user_id, tenant_id)
        return PermissionSnapshot(
            tenant_id=tenant_id,
            role_ids=frozenset(str(role_id) for role_id in role_ids),
            role_names=frozenset(str(name) for name in role_names),
            permissions=frozenset(str(code) for code in permissions),
            version=snapshot_version(
                tenant_id,
                frozenset(str(name) for name in role_names),
                frozenset(str(code) for code in permissions),
            ),
        )


class PermissionSnapshot:
    """Immutable per-(user, tenant) authorization snapshot (TECH-003 P2).

    Stored inside the issued tokens (claims) — no snapshot table: the token
    itself is the artifact, and the JWT signature guarantees integrity.
    """

    __slots__ = (
        "tenant_id",
        "role_ids",
        "role_names",
        "permissions",
        "version",
    )

    def __init__(
        self,
        *,
        tenant_id: str | None,
        role_ids: frozenset[str],
        role_names: frozenset[str],
        permissions: frozenset[str],
        version: str,
    ) -> None:
        self.tenant_id = tenant_id
        self.role_ids = frozenset(str(v) for v in role_ids)
        self.role_names = frozenset(str(v) for v in role_names)
        self.permissions = frozenset(str(v) for v in permissions)
        self.version = version

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PermissionSnapshot):
            return NotImplemented
        return (
            self.tenant_id == other.tenant_id
            and self.role_ids == other.role_ids
            and self.role_names == other.role_names
            and self.permissions == other.permissions
            and self.version == other.version
        )

    def __hash__(self) -> int:
        return hash(
            (
                self.tenant_id,
                self.role_ids,
                self.role_names,
                self.permissions,
                self.version,
            )
        )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return (
            "PermissionSnapshot("
            f"tenant_id={self.tenant_id!r}, "
            f"roles={sorted(self.role_names)!r}, "
            f"permissions={sorted(self.permissions)!r}, "
            f"version={self.version!r})"
        )