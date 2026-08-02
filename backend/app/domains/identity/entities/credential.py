from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.domains.identity.exceptions.identity_exceptions import CredentialInactiveError
from app.domains.identity.identifiers import CredentialId
from app.domains.identity.value_objects.password_hash import PasswordHash
from app.domains.shared.entity import Entity
from app.domains.shared.guard import Guard


@dataclass(kw_only=True)
class Credential(Entity[CredentialId]):
    credential_type: str = "password"
    password_hash: PasswordHash
    password_version: int = 1
    password_changed_at: datetime
    password_expires_at: datetime | None = None
    failed_attempts: int = 0
    locked_until: datetime | None = None
    is_active: bool = True

    def __post_init__(self) -> None:
        Guard.against_null(self.password_hash, "password_hash")
        Guard.against(self.password_version < 1, "password_version", "must be >= 1")
        Guard.against(self.failed_attempts < 0, "failed_attempts", "must be >= 0")

    def change_password(self, new_hash: PasswordHash, changed_at: datetime) -> None:
        Guard.against_null(new_hash, "new_hash")
        if not self.is_active:
            raise CredentialInactiveError()
        self.password_hash = new_hash
        self.password_version += 1
        self.password_changed_at = changed_at
        self.password_expires_at = None
        self.failed_attempts = 0
        self.locked_until = None

    def record_failed_attempt(
        self,
        now: datetime,
        max_attempts: int,
        lockout_minutes: int,
    ) -> bool:
        Guard.against(max_attempts < 1, "max_attempts", "must be >= 1")
        Guard.against(lockout_minutes < 1, "lockout_minutes", "must be >= 1")
        self.failed_attempts += 1
        if self.failed_attempts >= max_attempts:
            self.locked_until = now + timedelta(minutes=lockout_minutes)
            return True
        return False

    def record_success(self) -> None:
        self.failed_attempts = 0
        self.locked_until = None

    def is_locked(self, now: datetime) -> bool:
        return self.locked_until is not None and self.locked_until > now

    def is_expired(self, now: datetime) -> bool:
        return self.password_expires_at is not None and self.password_expires_at < now

    def activate(self) -> None:
        self.is_active = True

    def deactivate(self) -> None:
        self.is_active = False
