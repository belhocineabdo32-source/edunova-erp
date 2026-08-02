from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TenantMembership:
    """A tenant the principal belongs to, with the roles held there."""

    tenant_id: str
    role_ids: frozenset[str] = frozenset()
    role_names: frozenset[str] = frozenset()
