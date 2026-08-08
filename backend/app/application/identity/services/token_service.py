from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass(frozen=True, kw_only=True)
class JwtConfig:
    """Configuration-driven JWT parameters.

    Presented as an immutable value in the Application layer.
    Concrete resolution (env vars, files) lives in Infrastructure.

    Key rotation hook: ``verification_keys`` carries the previous signing
    keys that are still accepted during a rotation window. The issuer always
    signs with ``secret_key`` (the current key); validators accept tokens
    signed by ``secret_key`` OR any ``verification_keys`` entry. This lets an
    operator rotate the signing key without invalidating in-flight access
    tokens until their natural expiry.
    """

    secret_key: str
    algorithm: str = "HS256"
    issuer: str = "edunova-iam"
    audience: str | None = None
    access_token_ttl_minutes: int = 30
    refresh_token_ttl_days: int = 7
    verification_keys: tuple[str, ...] = ()

    def access_token_expiry(self, issued_at: datetime) -> datetime:
        return issued_at + timedelta(minutes=self.access_token_ttl_minutes)

    def refresh_token_expiry(self, issued_at: datetime) -> datetime:
        return issued_at + timedelta(days=self.refresh_token_ttl_days)


@dataclass(frozen=True, kw_only=True)
class TokenPair:
    """Authentication tokens returned after a successful login or refresh."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until access token expires


@dataclass(frozen=True, kw_only=True)
class TokenPayload:
    """Validated, decoded JWT claims — primitives only."""

    sub: str
    sid: str | None = None  # SessionId reference — access tokens carry it for logout
    jti: str | None = None  # refresh token id (refresh tokens) / access token id (access)
    roles: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)
    username: str | None = None
    tenant_id: str | None = None
    person_id: str | None = None
    # TECH-003: content-addressed id of the carried (tenant, roles, permissions)
    # snapshot. ``roles`` carries role NAMES (the snapshot's authorization
    # view per ADR-027) so token-only policy evaluation works without queries.
    snapshot_version: str | None = None
    token_type: str = "access"
    iat: datetime | None = None
    exp: datetime | None = None
    iss: str | None = None
    aud: str | None = None


class ITokenIssuer(ABC):
    """Issue signed access and refresh tokens.

    The key material, algorithm, and encoding live entirely behind this
    abstraction — the Application layer is never aware of a signing key.
    """

    @abstractmethod
    def issue_access_token(self, payload: TokenPayload) -> str:
        """Produce a signed access-token JWT for the given payload."""

    @abstractmethod
    def issue_refresh_token(self, payload: TokenPayload, jti: str | None = None) -> str:
        """Produce a signed refresh-token JWT identified by *jti*."""


class ITokenValidator(ABC):
    """Validate and decode a JWT, returning typed claims.

    Validation covers: signature, expiration (with clock-skew tolerance),
    issuer, audience, token-type claim, and algorithm enforcement.
    """

    @abstractmethod
    def validate(self, token: str) -> TokenPayload | None:
        """Return decoded claims when the token is valid; ``None`` otherwise.

        Validation failures (expired, mis-signed, wrong algorithm, missing
        claims) return ``None`` — the caller decides whether to surface a
        ``Failure(code="UNAUTHORIZED")`` or take other action.
        """