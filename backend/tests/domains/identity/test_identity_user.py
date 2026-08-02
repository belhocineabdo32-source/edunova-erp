from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.domains.identity.entities.user import User, UserStatus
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
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.password_hash import PasswordHash
from app.domains.identity.value_objects.username import Username
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.identifier import PersonId, UserId

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
HASH_V1 = PasswordHash(value="$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$dmVyc2lvbjF2YWx1ZWhlcmU")
HASH_V2 = PasswordHash(value="$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$dmVyc2lvbjJ2YWx1ZWhlcmU")
AUDIT = AuditInfo(created_at=NOW)


def make_user(**overrides):
    params = dict(
        user_id=UserId("user-1"),
        email=Email(value="student@example.com"),
        username=Username(value="alice"),
        person_id=PersonId("person-1"),
        password_hash=HASH_V1,
        audit_info=AUDIT,
        now=NOW,
    )
    params.update(overrides)
    return User.create(**params)


class TestUserStatus:
    def test_valid_statuses(self):
        assert UserStatus.valid_statuses() == [
            "PENDING",
            "ACTIVE",
            "SUSPENDED",
            "LOCKED",
            "TERMINATED",
        ]

    def test_terminal_statuses(self):
        assert UserStatus.terminal_statuses() == ["TERMINATED"]

    def test_can_transition_to(self):
        assert UserStatus.can_transition_to("PENDING", "ACTIVE") is True
        assert UserStatus.can_transition_to("ACTIVE", "SUSPENDED") is True
        assert UserStatus.can_transition_to("ACTIVE", "LOCKED") is True
        assert UserStatus.can_transition_to("SUSPENDED", "ACTIVE") is True
        assert UserStatus.can_transition_to("LOCKED", "ACTIVE") is True

    def test_invalid_transitions(self):
        assert UserStatus.can_transition_to("ACTIVE", "PENDING") is False
        assert UserStatus.can_transition_to("PENDING", "SUSPENDED") is False
        assert UserStatus.can_transition_to("PENDING", "LOCKED") is False
        assert UserStatus.can_transition_to("TERMINATED", "ACTIVE") is False


class TestUserCreation:
    def test_create_records_user_created_event(self):
        user = make_user()
        events = user.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, UserCreated)
        assert event.user_id == "user-1"
        assert event.email == "student@example.com"
        assert event.username == "alice"
        assert event.person_id == "person-1"
        assert event.aggregate_id == "user-1"
        assert event.aggregate_type == "User"

    def test_create_defaults_to_pending(self):
        assert make_user().status == UserStatus.PENDING

    def test_create_with_password_hash_attaches_credential(self):
        user = make_user()
        assert len(user.credentials) == 1
        assert user.credentials[0].password_hash == HASH_V1

    def test_create_without_password_hash_has_no_credential(self):
        user = make_user(password_hash=None)
        assert user.credentials == []

    def test_create_version_starts_at_one(self):
        assert make_user().version == 1

    def test_create_with_explicit_user_id(self):
        user = make_user(user_id=UserId("fixed-id"))
        assert str(user.id) == "fixed-id"

    def test_identity_by_id(self):
        assert make_user().id == make_user().id
        assert make_user(user_id=UserId("user-1")).id == UserId("user-1")
        assert make_user(user_id=UserId("user-1")).id != UserId("user-2")


class TestUserLifecycle:
    def test_activate(self):
        user = make_user()
        user.pull_events()
        user.activate(NOW + timedelta(days=1))
        assert user.status == UserStatus.ACTIVE
        assert isinstance(user.pull_events()[0], UserActivated)
        assert user.version == 2

    def test_disable(self):
        user = make_user()
        user.pull_events()
        user.activate(NOW)
        user.disable(NOW + timedelta(days=1), reason="policy")
        assert user.status == UserStatus.SUSPENDED
        events = user.pull_events()
        assert isinstance(events[0], UserActivated)
        assert isinstance(events[1], UserDisabled)
        assert events[1].reason == "policy"
        assert all(not c.is_active for c in user.credentials)

    def test_reactivate(self):
        user = make_user()
        user.pull_events()
        user.activate(NOW)
        user.disable(NOW)
        user.reactivate(NOW + timedelta(days=2))
        assert user.status == UserStatus.ACTIVE
        events = user.pull_events()
        assert isinstance(events[2], UserReactivated)
        assert all(c.is_active for c in user.credentials)

    def test_lock_and_unlock(self):
        user = make_user()
        user.pull_events()
        user.activate(NOW)
        user.lock(NOW + timedelta(days=1))
        assert user.status == UserStatus.LOCKED
        user.unlock(NOW + timedelta(days=2))
        assert user.status == UserStatus.ACTIVE
        events = user.pull_events()
        assert isinstance(events[1], UserLocked)
        assert isinstance(events[2], UserUnlocked)

    def test_terminate(self):
        user = make_user()
        user.pull_events()
        user.activate(NOW)
        user.terminate(NOW + timedelta(days=1), reason="gdpr")
        assert user.status == UserStatus.TERMINATED
        events = user.pull_events()
        assert isinstance(events[0], UserActivated)
        assert isinstance(events[1], UserTerminated)
        assert events[1].reason == "gdpr"
        assert all(not c.is_active for c in user.credentials)

    def test_invalid_transition_raises(self):
        user = make_user()
        user.terminate(NOW)
        with pytest.raises(InvalidUserStateError):
            user.activate(NOW + timedelta(days=1))


class TestUserPassword:
    def test_change_password_rotates_credential_version(self):
        user = make_user()
        user.pull_events()
        user.change_password(HASH_V2, NOW + timedelta(days=30))
        assert user.password_credential().password_hash == HASH_V2
        assert user.password_credential().password_version == 2
        events = user.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], PasswordChanged)
        assert events[0].password_version == 2

    def test_change_password_terminated_rejected(self):
        user = make_user()
        user.terminate(NOW)
        with pytest.raises(InvalidUserStateError):
            user.change_password(HASH_V2, NOW)

    def test_change_password_without_credential_raises(self):
        user = make_user(password_hash=None)
        with pytest.raises(CredentialNotFoundError):
            user.change_password(HASH_V2, NOW)

    def test_add_credential(self):
        user = make_user(password_hash=None)
        from app.domains.identity.entities.credential import Credential
        from app.domains.identity.identifiers import CredentialId

        user.add_credential(
            Credential(
                id=CredentialId("cred-extra"),
                password_hash=HASH_V1,
                password_changed_at=NOW,
            )
        )
        assert len(user.credentials) == 1
        assert user.version == 2

    def test_password_credential_missing_raises(self):
        user = make_user(password_hash=None)
        with pytest.raises(CredentialNotFoundError):
            user.password_credential()
