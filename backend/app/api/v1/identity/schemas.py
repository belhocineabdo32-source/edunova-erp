from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

# ==========================
# Authentication Request/Response
# ==========================


class LoginRequest(BaseModel):
    """POST /api/v1/auth/login request body."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=1, max_length=128, description="Plaintext password")


class LoginResponse(BaseModel):
    """POST /api/v1/auth/login response body."""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type (always 'bearer')")
    expires_in: int = Field(..., description="Access token lifetime in seconds")
    user_id: str = Field(..., description="Authenticated user ID")
    username: str | None = Field(None, description="Username if set")
    email: str = Field(..., description="User email")
    roles: list[str] = Field(default_factory=list, description="Role identifiers")
    permissions: list[str] = Field(default_factory=list, description="Permission codes")
    tenant_id: str | None = Field(None, description="Active tenant selected at login (ADR-027 §9.1 default membership; None for global/system users)")
    snapshot_version: str | None = Field(None, description="Content-addressed id of the carried permission snapshot")


class RefreshRequest(BaseModel):
    """POST /api/v1/auth/refresh request body."""

    refresh_token: str = Field(..., description="Valid refresh token")


class RefreshResponse(BaseModel):
    """POST /api/v1/auth/refresh response body."""

    access_token: str = Field(..., description="New JWT access token")
    refresh_token: str = Field(..., description="New JWT refresh token (rotated)")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token lifetime in seconds")
    user_id: str = Field(..., description="Authenticated user ID")
    username: str | None = Field(None, description="Username if set")
    email: str = Field(..., description="User email")
    roles: list[str] = Field(default_factory=list, description="Role identifiers")
    permissions: list[str] = Field(default_factory=list, description="Permission codes")
    tenant_id: str | None = Field(None, description="Active tenant carried through refresh")
    snapshot_version: str | None = Field(None, description="Content-addressed version of the permission snapshot")


class LogoutResponse(BaseModel):
    """POST /api/v1/auth/logout response body."""

    success: bool = Field(default=True, description="Logout successful")


# ==========================
# User Request/Response
# ==========================


class UserCreateRequest(BaseModel):
    """POST /api/v1/users request body."""

    email: EmailStr = Field(..., description="User email address")
    username: str | None = Field(None, min_length=3, max_length=50, description="Optional username")
    person_id: str | None = Field(None, description="Person ID from Admission BC")
    password: str | None = Field(None, min_length=8, max_length=128, description="Initial password (optional)")


class UserResponse(BaseModel):
    """User representation in responses."""

    id: str = Field(..., description="User identifier")
    email: str = Field(..., description="Email address")
    username: str | None = Field(None, description="Username")
    person_id: str | None = Field(None, description="Person ID reference")
    status: str = Field(..., description="User status (PENDING/ACTIVE/SUSPENDED/LOCKED/TERMINATED)")
    password_version: int = Field(default=0, description="Current password version")
    created_at: datetime | None = Field(None, description="Creation timestamp")
    updated_at: datetime | None = Field(None, description="Last update timestamp")


class UserListResponse(BaseModel):
    """GET /api/v1/users response (if list endpoint added)."""

    users: list[UserResponse]


# ==========================
# Role Request/Response
# ==========================


class RoleCreateRequest(BaseModel):
    """POST /api/v1/roles request body."""

    name: str = Field(..., min_length=1, max_length=100, description="Role name")
    tenant_id: str | None = Field(None, description="Tenant/school scope")
    description: str | None = Field(None, max_length=255, description="Role description")
    is_system: bool = Field(default=False, description="System role (immutable)")
    permissions: list[str] = Field(default_factory=list, description="Permission codes")


class RoleResponse(BaseModel):
    """Role representation in responses."""

    id: str = Field(..., description="Role identifier")
    name: str = Field(..., description="Role name")
    tenant_id: str | None = Field(None, description="Tenant scope")
    description: str | None = Field(None, description="Description")
    is_system: bool = Field(default=False, description="System role flag")
    permissions: list[str] = Field(default_factory=list, description="Permission codes")
    created_at: datetime | None = Field(None, description="Creation timestamp")


class RoleListResponse(BaseModel):
    """GET /api/v1/roles response."""

    roles: list[RoleResponse]


class RolePermissionGrantRequest(BaseModel):
    """POST /api/v1/roles/{role_id}/permissions request body.

    Grants one permission code to an existing role. This is the ordinary
    role/permission administration mechanism: any well-formed
    ``<module>.<action>`` code may be granted, because ``PermissionCode`` is
    pattern-validated with no whitelist and permissions are stored as grant
    rows rather than rows of a catalogue table. It is what makes a capability
    such as ``admission.decide`` configurable for a Receptionist (or any other
    non-system role) without a code change.
    """

    permission_code: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Permission code to grant, e.g. 'admission.decide'",
    )


# ==========================
# Role Assignment Request/Response
# ==========================


class RoleAssignRequest(BaseModel):
    """POST /api/v1/roles/assign request body."""

    user_id: str = Field(..., description="User ID to assign role to")
    role_id: str = Field(..., description="Role ID to assign")
    tenant_id: str | None = Field(None, description="Tenant scope")
    valid_from: datetime | None = Field(None, description="Assignment start (UTC)")
    valid_until: datetime | None = Field(None, description="Assignment end (UTC)")


class RoleRevokeRequest(BaseModel):
    """POST /api/v1/roles/revoke request body."""

    assignment_id: str = Field(..., description="Role assignment ID to revoke")


class RoleAssignmentResponse(BaseModel):
    """Role assignment representation."""

    id: str = Field(..., description="Assignment identifier")
    user_id: str = Field(..., description="User ID")
    role_id: str = Field(..., description="Role ID")
    tenant_id: str | None = Field(None, description="Tenant scope")
    is_active: bool = Field(..., description="Currently active")
    valid_from: datetime | None = Field(None, description="Start time")
    valid_until: datetime | None = Field(None, description="End time")
    revoked_at: datetime | None = Field(None, description="Revocation time")
    created_at: datetime | None = Field(None, description="Creation timestamp")


class UserRolesResponse(BaseModel):
    """GET /api/v1/users/{id}/roles response."""

    assignments: list[RoleAssignmentResponse]


# ==========================
# Session Request/Response
# ==========================


class SessionResponse(BaseModel):
    """Session representation in responses."""

    id: str = Field(..., description="Session identifier")
    user_id: str = Field(..., description="User ID")
    issued_at: datetime = Field(..., description="Issue timestamp (UTC)")
    expires_at: datetime = Field(..., description="Expiry timestamp (UTC)")
    is_active: bool = Field(..., description="Currently active")
    last_seen_at: datetime | None = Field(None, description="Last activity")
    revoked_at: datetime | None = Field(None, description="Revocation time")
    ip_address: str | None = Field(None, description="Client IP")
    user_agent: str | None = Field(None, description="Client User-Agent")
    auth_method: str = Field(default="password", description="Authentication method")


class UserSessionsResponse(BaseModel):
    """GET /api/v1/users/{id}/sessions response."""

    sessions: list[SessionResponse]


# ==========================
# Error Response
# ==========================


class ErrorResponse(BaseModel):
    """Standard error response."""

    code: str = Field(..., description="Error code")
    message: str = Field(..., description="Human-readable message")
    details: dict | None = Field(None, description="Additional context")


class ValidationErrorResponse(BaseModel):
    """Validation error response (422)."""

    code: str = Field(default="VALIDATION_ERROR")
    message: str = Field(default="Request validation failed")
    details: list[dict] = Field(default_factory=list)


# ==========================
# Authorization Request/Response
# ==========================


class EffectivePermissionsResponse(BaseModel):
    """Effective permission snapshot for the current tenant."""

    user_id: str = Field(..., description="User identifier")
    tenant_id: str | None = Field(None, description="Active tenant scope")
    permissions: list[str] = Field(
        default_factory=list, description="Effective permission codes"
    )


class PermissionCheckRequest(BaseModel):
    """POST /api/v1/permissions/check request body."""

    code: str = Field(..., description="Permission code to check (module.action[.resource])")
    resource_owner_tenant_id: str | None = Field(
        None, description="Owning tenant of the resource, for scope checks"
    )


class PermissionCheckResponse(BaseModel):
    """Outcome of a permission check."""

    code: str = Field(..., description="Checked permission code")
    allowed: bool = Field(..., description="Whether the permission is granted")
    tenant_id: str | None = Field(None, description="Active tenant scope")
    reason: str | None = Field(None, description="Reason when denied")


# ==========================
# Tenant Request/Response
# ==========================


class TenantMembershipResponse(BaseModel):
    """A tenant the user belongs to."""

    tenant_id: str = Field(..., description="Tenant identifier")
    role_ids: list[str] = Field(default_factory=list, description="Role identifiers")
    role_names: list[str] = Field(default_factory=list, description="Role names")


class TenantListResponse(BaseModel):
    """GET /api/v1/tenants response."""

    tenants: list[TenantMembershipResponse]


class SwitchTenantRequest(BaseModel):
    """POST /api/v1/tenants/switch request body."""

    tenant_id: str = Field(..., min_length=1, description="Target tenant to switch to")


class SwitchTenantResponse(BaseModel):
    """Fresh access token after a tenant switch."""

    access_token: str = Field(..., description="New JWT access token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token lifetime in seconds")
    tenant_id: str | None = Field(None, description="New active tenant")
    roles: list[str] = Field(default_factory=list, description="Role identifiers")
    permissions: list[str] = Field(
        default_factory=list, description="Permission codes"
    )