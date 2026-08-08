from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True, kw_only=True)
class LoginRequest:
    """Credentials for authentication.

    Plaintext, transient — never persisted or logged.
    """

    email: str
    password: str
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True, kw_only=True)
class LoginResult:
    """Outcome of a successful login.

    Carries the token pair and a minimal identity snapshot sufficient for
    the Presentation layer to construct a response (headers / JSON body).
    """

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: str
    username: str | None = None
    email: str = ""
    roles: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)
    tenant_id: str | None = None
    snapshot_version: str | None = None


class IAuthenticationService(ABC):
    """Application-level authentication orchestration.

    Depends on the Identity repositories (via injected ABCs), the password
    primitives (IPasswordHasher / IPasswordVerifier), and the token primitives
    (ITokenIssuer / ITokenValidator). Implementation lives in Infrastructure
    where concrete hashing and JWT libraries exist.
    """

    @abstractmethod
    def login(self, request: LoginRequest) -> LoginResult:
        """Authenticate credentials and produce token pairs.

        Flow: load User → load Credential → verify password → validate user
        state → create Session (via CreateSessionCommand handler) → issue JWT
        access + refresh → return LoginResult.

        Raises ``UnauthorizedOperation`` on invalid credentials.
        """

    @abstractmethod
    def logout(self, access_token: str) -> None:
        """Revoke the current session identified by the access token.

        Flow: decode token → load Session → revoke → persist.
        """

    @abstractmethod
    def refresh(self, refresh_token: str) -> LoginResult:
        """Exchange a valid refresh token for a new token pair.

        Flow: validate refresh token → load Session → verify session →
        rotate refresh token → issue new access token → persist Session.

        Raises ``UnauthorizedOperation`` when the token is expired, revoked,
        or invalid.
        """