from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from app.domains.identity.events.identity_events import (
    SessionCreated,
    SessionExpired,
    SessionRevoked,
)
from app.domains.identity.exceptions.identity_exceptions import (
    InvalidSessionWindowError,
    SessionAlreadyRevokedError,
)
from app.domains.identity.identifiers import RefreshTokenId, SessionId
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.guard import Guard
from app.domains.shared.identifier import UserId


@dataclass(kw_only=True)
class Session(AggregateRoot[SessionId]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    user_id: UserId
    refresh_token_id: RefreshTokenId
    refresh_token_hash: str
    issued_at: datetime
    expires_at: datetime
    last_seen_at: datetime | None = None
    revoked_at: datetime | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    auth_method: str = "password"
    audit_info: AuditInfo

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    def __post_init__(self) -> None:
        Guard.against_null(self.user_id, "user_id")
        Guard.against_null(self.refresh_token_id, "refresh_token_id")
        Guard.against_empty(self.refresh_token_hash, "refresh_token_hash")
        if self.expires_at <= self.issued_at:
            raise InvalidSessionWindowError()

    @staticmethod
    def create(
        user_id: UserId,
        refresh_token_id: RefreshTokenId,
        refresh_token_hash: str,
        issued_at: datetime,
        expires_at: datetime,
        ip_address: str | None = None,
        user_agent: str | None = None,
        auth_method: str = "password",
        audit_info: AuditInfo | None = None,
        session_id: SessionId | None = None,
    ) -> Session:
        session = Session(
            id=session_id or SessionId(str(uuid.uuid4())),
            user_id=user_id,
            refresh_token_id=refresh_token_id,
            refresh_token_hash=refresh_token_hash,
            issued_at=issued_at,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
            auth_method=auth_method,
            audit_info=audit_info or AuditInfo(created_at=issued_at),
        )
        session.record_event(
            SessionCreated(
                aggregate_id=str(session.id),
                aggregate_type="Session",
                session_id=str(session.id),
                user_id=str(user_id),
                issued_at=session.issued_at,
                expires_at=session.expires_at,
            )
        )
        return session

    def is_active_at(self, at: datetime) -> bool:
        return self.revoked_at is None and at <= self.expires_at

    def is_expired_at(self, at: datetime) -> bool:
        return self.revoked_at is None and at > self.expires_at

    def revoke(self, at: datetime) -> None:
        if self.revoked_at is not None:
            raise SessionAlreadyRevokedError(str(self.id))
        self.revoked_at = at
        self._increment_version()
        self.record_event(
            SessionRevoked(
                aggregate_id=str(self.id),
                aggregate_type="Session",
                session_id=str(self.id),
                user_id=str(self.user_id),
            )
        )

    def expire(self, at: datetime) -> None:
        if self.revoked_at is not None:
            raise SessionAlreadyRevokedError(str(self.id))
        self.revoked_at = at
        self._increment_version()
        self.record_event(
            SessionExpired(
                aggregate_id=str(self.id),
                aggregate_type="Session",
                session_id=str(self.id),
                user_id=str(self.user_id),
            )
        )

    def touch(self, at: datetime) -> None:
        self.last_seen_at = at
        self._increment_version()
