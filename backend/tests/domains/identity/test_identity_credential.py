from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.domains.identity.entities.credential import Credential
from app.domains.identity.exceptions.identity_exceptions import CredentialInactiveError
from app.domains.identity.identifiers import CredentialId
from app.domains.identity.value_objects.password_hash import PasswordHash

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
HASH_V1 = PasswordHash(value="$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$dmVyc2lvbjF2YWx1ZWhlcmU")
HASH_V2 = PasswordHash(value="$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$dmVyc2lvbjJ2YWx1ZWhlcmU")


def make_credential(**overrides):
    params = dict(
        id=CredentialId("cred-1"),
        password_hash=HASH_V1,
        password_version=1,
        password_changed_at=NOW,
    )
    params.update(overrides)
    return Credential(**params)


class TestCredentialLifecycle:
    def test_identity_by_id(self):
        assert make_credential(id=CredentialId("cred-1")) == make_credential(id=CredentialId("cred-1"))
        assert make_credential(id=CredentialId("cred-1")) != make_credential(id=CredentialId("cred-2"))

    def test_change_password_rotates_version(self):
        credential = make_credential()
        changed_at = NOW + timedelta(days=30)
        credential.change_password(HASH_V2, changed_at)
        assert credential.password_hash == HASH_V2
        assert credential.password_version == 2
        assert credential.password_changed_at == changed_at

    def test_change_password_resets_failure_state(self):
        credential = make_credential(failed_attempts=3, locked_until=NOW + timedelta(hours=1))
        credential.change_password(HASH_V2, NOW + timedelta(days=1))
        assert credential.failed_attempts == 0
        assert credential.locked_until is None
        assert credential.password_expires_at is None

    def test_change_password_inactive_rejected(self):
        credential = make_credential(is_active=False)
        with pytest.raises(CredentialInactiveError):
            credential.change_password(HASH_V2, NOW)

    def test_activate_and_deactivate(self):
        credential = make_credential()
        credential.deactivate()
        assert credential.is_active is False
        credential.activate()
        assert credential.is_active is True


class TestFailedAttempts:
    def test_failed_attempt_below_threshold(self):
        credential = make_credential()
        locked = credential.record_failed_attempt(NOW, max_attempts=5, lockout_minutes=15)
        assert locked is False
        assert credential.failed_attempts == 1
        assert credential.locked_until is None

    def test_failed_attempt_at_threshold_locks(self):
        credential = make_credential()
        for _ in range(5):
            locked = credential.record_failed_attempt(NOW, max_attempts=5, lockout_minutes=15)
        assert locked is True
        assert credential.locked_until == NOW + timedelta(minutes=15)
        assert credential.is_locked(NOW + timedelta(minutes=5)) is True

    def test_is_locked_after_window_expires(self):
        credential = make_credential(locked_until=NOW + timedelta(minutes=15))
        assert credential.is_locked(NOW + timedelta(minutes=15, seconds=1)) is False

    def test_record_success_resets(self):
        credential = make_credential(failed_attempts=4, locked_until=NOW + timedelta(minutes=15))
        credential.record_success()
        assert credential.failed_attempts == 0
        assert credential.locked_until is None

    def test_invalid_threshold_rejected(self):
        credential = make_credential()
        with pytest.raises(Exception):
            credential.record_failed_attempt(NOW, max_attempts=0, lockout_minutes=15)


class TestCredentialExpiry:
    def test_is_expired_before_deadline(self):
        credential = make_credential(password_expires_at=NOW + timedelta(days=90))
        assert credential.is_expired(NOW) is False

    def test_is_expired_after_deadline(self):
        credential = make_credential(password_expires_at=NOW + timedelta(days=90))
        assert credential.is_expired(NOW + timedelta(days=91)) is True

    def test_no_expiry_never_expired(self):
        credential = make_credential()
        assert credential.is_expired(NOW + timedelta(days=3650)) is False


class TestCredentialInvariants:
    def test_password_version_must_be_positive(self):
        with pytest.raises(Exception):
            make_credential(password_version=0)

    def test_failed_attempts_must_not_be_negative(self):
        with pytest.raises(Exception):
            make_credential(failed_attempts=-1)

    def test_password_hash_required(self):
        with pytest.raises(Exception):
            make_credential(password_hash=None)
