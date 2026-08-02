from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class UserCreated(DomainEvent):
    user_id: str
    email: str
    username: str | None = None
    person_id: str | None = None


@dataclass(frozen=True, kw_only=True)
class UserActivated(DomainEvent):
    user_id: str


@dataclass(frozen=True, kw_only=True)
class UserDisabled(DomainEvent):
    user_id: str
    reason: str | None = None


@dataclass(frozen=True, kw_only=True)
class UserReactivated(DomainEvent):
    user_id: str


@dataclass(frozen=True, kw_only=True)
class UserLocked(DomainEvent):
    user_id: str
    reason: str | None = None


@dataclass(frozen=True, kw_only=True)
class UserUnlocked(DomainEvent):
    user_id: str


@dataclass(frozen=True, kw_only=True)
class UserTerminated(DomainEvent):
    user_id: str
    reason: str | None = None


@dataclass(frozen=True, kw_only=True)
class PasswordChanged(DomainEvent):
    user_id: str
    password_version: int


@dataclass(frozen=True, kw_only=True)
class RoleAssigned(DomainEvent):
    assignment_id: str
    user_id: str
    role_id: str


@dataclass(frozen=True, kw_only=True)
class RoleRevoked(DomainEvent):
    assignment_id: str
    user_id: str
    role_id: str


@dataclass(frozen=True, kw_only=True)
class SessionCreated(DomainEvent):
    session_id: str
    user_id: str
    issued_at: datetime
    expires_at: datetime


@dataclass(frozen=True, kw_only=True)
class SessionRevoked(DomainEvent):
    session_id: str
    user_id: str


@dataclass(frozen=True, kw_only=True)
class SessionExpired(DomainEvent):
    session_id: str
    user_id: str
