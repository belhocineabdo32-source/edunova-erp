from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import ClassVar

from app.domains.identity.entities.credential import Credential
from app.domains.identity.events.identity_events import (
    PasswordChanged,
    UserActivated,
    UserCreated,
    UserDisabled,
    UserLocked,
    UserReactivated,
    UserTerminated,
    UserUnlocked,
)
from app.domains.identity.exceptions.identity_exceptions import (
    CredentialNotFoundError,
    InvalidUserStateError,
)
from app.domains.identity.identifiers import CredentialId
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.password_hash import PasswordHash
from app.domains.identity.value_objects.username import Username
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.guard import Guard
from app.domains.shared.identifier import PersonId, UserId


class UserStatus:
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    LOCKED = "LOCKED"
    TERMINATED = "TERMINATED"

    _TRANSITIONS: ClassVar[dict[str, tuple[str, ...]]] = {
        PENDING: (ACTIVE, TERMINATED),
        ACTIVE: (SUSPENDED, LOCKED, TERMINATED),
        SUSPENDED: (ACTIVE, TERMINATED),
        LOCKED: (ACTIVE, TERMINATED),
        TERMINATED: (),
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._TRANSITIONS.get(current, ())

    @classmethod
    def valid_statuses(cls) -> list[str]:
        return list(cls._TRANSITIONS)

    @classmethod
    def terminal_statuses(cls) -> list[str]:
        return [status for status, targets in cls._TRANSITIONS.items() if not targets]


@dataclass(kw_only=True)
class User(AggregateRoot[UserId]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    email: Email
    username: Username | None = None
    person_id: PersonId | None = None
    status: str = UserStatus.PENDING
    credentials: list[Credential] = field(default_factory=list)
    audit_info: AuditInfo

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(
        email: Email,
        username: Username | None = None,
        person_id: PersonId | None = None,
        password_hash: PasswordHash | None = None,
        audit_info: AuditInfo | None = None,
        user_id: UserId | None = None,
        now: datetime | None = None,
    ) -> User:
        now = now or datetime.now(timezone.utc)
        user = User(
            id=user_id or UserId(str(uuid.uuid4())),
            email=email,
            username=username,
            person_id=person_id,
            audit_info=audit_info or AuditInfo(created_at=now),
        )
        if password_hash is not None:
            user.credentials.append(
                Credential(
                    id=CredentialId(str(uuid.uuid4())),
                    password_hash=password_hash,
                    password_changed_at=now,
                )
            )
        user.record_event(
            UserCreated(
                aggregate_id=str(user.id),
                aggregate_type="User",
                user_id=str(user.id),
                email=str(email),
                username=str(username) if username else None,
                person_id=str(person_id) if person_id else None,
            )
        )
        return user

    def password_credential(self) -> Credential:
        for credential in self.credentials:
            if credential.credential_type == "password":
                return credential
        raise CredentialNotFoundError()

    def add_credential(self, credential: Credential) -> None:
        Guard.against_null(credential, "credential")
        self.credentials.append(credential)
        self._increment_version()

    def change_password(self, new_hash: PasswordHash, changed_at: datetime) -> None:
        if self.status == UserStatus.TERMINATED:
            raise InvalidUserStateError(self.status, "change_password")
        credential = self.password_credential()
        credential.change_password(new_hash, changed_at)
        self._increment_version()
        self.audit_info = self.audit_info.touch(changed_at)
        self.record_event(
            PasswordChanged(
                aggregate_id=str(self.id),
                aggregate_type="User",
                user_id=str(self.id),
                password_version=credential.password_version,
            )
        )

    def _transition(self, target: str, at: datetime) -> None:
        if not UserStatus.can_transition_to(self.status, target):
            raise InvalidUserStateError(self.status, target)
        self.status = target
        self._increment_version()
        self.audit_info = self.audit_info.touch(at)

    def activate(self, at: datetime) -> None:
        self._transition(UserStatus.ACTIVE, at)
        self.record_event(
            UserActivated(
                aggregate_id=str(self.id),
                aggregate_type="User",
                user_id=str(self.id),
            )
        )

    def disable(self, at: datetime, reason: str | None = None) -> None:
        self._transition(UserStatus.SUSPENDED, at)
        for credential in self.credentials:
            credential.deactivate()
        self.record_event(
            UserDisabled(
                aggregate_id=str(self.id),
                aggregate_type="User",
                user_id=str(self.id),
                reason=reason,
            )
        )

    def reactivate(self, at: datetime) -> None:
        self._transition(UserStatus.ACTIVE, at)
        for credential in self.credentials:
            credential.activate()
        self.record_event(
            UserReactivated(
                aggregate_id=str(self.id),
                aggregate_type="User",
                user_id=str(self.id),
            )
        )

    def lock(self, at: datetime, reason: str | None = None) -> None:
        self._transition(UserStatus.LOCKED, at)
        self.record_event(
            UserLocked(
                aggregate_id=str(self.id),
                aggregate_type="User",
                user_id=str(self.id),
                reason=reason,
            )
        )

    def unlock(self, at: datetime) -> None:
        self._transition(UserStatus.ACTIVE, at)
        self.record_event(
            UserUnlocked(
                aggregate_id=str(self.id),
                aggregate_type="User",
                user_id=str(self.id),
            )
        )

    def terminate(self, at: datetime, reason: str | None = None) -> None:
        self._transition(UserStatus.TERMINATED, at)
        for credential in self.credentials:
            credential.deactivate()
        self.record_event(
            UserTerminated(
                aggregate_id=str(self.id),
                aggregate_type="User",
                user_id=str(self.id),
                reason=reason,
            )
        )
