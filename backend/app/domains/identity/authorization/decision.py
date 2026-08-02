from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class AuthorizationDecision(Enum):
    """Outcome of a single policy evaluation."""

    ALLOW = "allow"
    DENY = "deny"


@dataclass(frozen=True)
class AuthorizationFailure:
    """Structured reason for a DENY — primitives only."""

    code: str
    message: str
    policy: str | None = None
    details: dict | None = None


@dataclass(frozen=True)
class AuthorizationResult:
    """Decision plus the failure that explains a DENY."""

    decision: AuthorizationDecision
    failure: AuthorizationFailure | None = None

    @property
    def is_allowed(self) -> bool:
        return self.decision is AuthorizationDecision.ALLOW

    @property
    def is_denied(self) -> bool:
        return self.decision is AuthorizationDecision.DENY

    @classmethod
    def allow(cls) -> AuthorizationResult:
        return cls(decision=AuthorizationDecision.ALLOW)

    @classmethod
    def deny(cls, failure: AuthorizationFailure | None = None) -> AuthorizationResult:
        return cls(decision=AuthorizationDecision.DENY, failure=failure)
