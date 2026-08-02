from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class UserDTO:
    """Read model for the User aggregate — primitives only."""

    id: str
    email: str
    status: str
    username: str | None = None
    person_id: str | None = None
    password_version: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True)
class RoleDTO:
    """Read model for the Role aggregate — primitives only."""

    id: str
    name: str
    is_system: bool = False
    tenant_id: str | None = None
    description: str | None = None
    permissions: list[str] = field(default_factory=list)
    created_at: datetime | None = None


@dataclass(frozen=True)
class RoleAssignmentDTO:
    """Read model for the RoleAssignment aggregate — primitives only."""

    id: str
    user_id: str
    role_id: str
    is_active: bool = True
    tenant_id: str | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class SessionDTO:
    """Read model for the Session aggregate — primitives only.

    ``refresh_token_hash`` is intentionally never exposed through a read
    model; session state is described by lifecycle and metadata fields.
    """

    id: str
    user_id: str
    issued_at: datetime
    expires_at: datetime
    is_active: bool = True
    last_seen_at: datetime | None = None
    revoked_at: datetime | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    auth_method: str = "password"
