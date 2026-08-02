from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.domains.identity.entities.session import Session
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
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.identifier import UserId

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
AUDIT = AuditInfo(created_at=NOW)
USER_ID = UserId("user-1")
REFRESH_ID = RefreshTokenId("refresh-1")
TOKEN_HASH = "$argon2id$v=19$m=65536,t=3,p=4$c2Vzc2lvbnRva2Vu$c2Vzc2lvbnRva2VuaGFzaA"


def make_session(**overrides):
    params = dict(
        user_id=USER_ID,
        refresh_token_id=REFRESH_ID,
        refresh_token_hash=TOKEN_HASH,
        issued_at=NOW,
        expires_at=NOW + timedelta(hours=24),
        ip_address="127.0.0.1",
        user_agent="pytest",
        auth_method="password",
        audit_info=AUDIT,
        session_id=SessionId("session-1"),
    )
    params.update(overrides)
    return Session.create(**params)


class TestSessionCreation:
    def test_create_records_session_created_event(self):
        session = make_session()
        events = session.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, SessionCreated)
        assert event.session_id == "session-1"
        assert event.user_id == "user-1"
        assert event.issued_at == NOW
        assert event.expires_at == NOW + timedelta(hours=24)
        assert event.aggregate_type == "Session"

    def test_create_holds_context(self):
        session = make_session()
        assert session.user_id == USER_ID
        assert session.refresh_token_id == REFRESH_ID
        assert session.refresh_token_hash == TOKEN_HASH
        assert session.auth_method == "password"
        assert session.version == 1

    def test_identity_by_id(self):
        assert make_session().id == make_session().id
        assert make_session(session_id=SessionId("s1")).id == SessionId("s1")
        assert make_session(session_id=SessionId("s1")).id != SessionId("s2")

    def test_inverted_window_rejected(self):
        with pytest.raises(InvalidSessionWindowError):
            make_session(expires_at=NOW - timedelta(hours=1))

    def test_equal_boundaries_rejected(self):
        with pytest.raises(InvalidSessionWindowError):
            make_session(expires_at=NOW)

    def test_null_user_rejected(self):
        with pytest.raises(Exception):
            make_session(user_id=None)

    def test_empty_token_hash_rejected(self):
        with pytest.raises(Exception):
            make_session(refresh_token_hash="  ")


class TestSessionLifecycle:
    def test_active_within_window(self):
        session = make_session()
        assert session.is_active_at(NOW + timedelta(hours=1)) is True
        assert session.is_active_at(NOW + timedelta(hours=24)) is True

    def test_expired_after_window(self):
        session = make_session()
        assert session.is_active_at(NOW + timedelta(hours=25)) is False
        assert session.is_expired_at(NOW + timedelta(hours=25)) is True

    def test_not_expired_within_window(self):
        session = make_session()
        assert session.is_expired_at(NOW + timedelta(hours=1)) is False

    def test_revoke(self):
        session = make_session()
        revoked_at = NOW + timedelta(hours=2)
        session.revoke(revoked_at)
        assert session.revoked_at == revoked_at
        assert session.is_active_at(revoked_at) is False
        assert session.version == 2
        events = session.pull_events()
        assert isinstance(events[1], SessionRevoked)

    def test_double_revoke_rejected(self):
        session = make_session()
        session.revoke(NOW)
        with pytest.raises(SessionAlreadyRevokedError):
            session.revoke(NOW + timedelta(minutes=1))

    def test_expire(self):
        session = make_session()
        session.expire(NOW + timedelta(hours=25))
        assert session.revoked_at is not None
        events = session.pull_events()
        assert isinstance(events[1], SessionExpired)

    def test_expire_after_revoke_rejected(self):
        session = make_session()
        session.revoke(NOW)
        with pytest.raises(SessionAlreadyRevokedError):
            session.expire(NOW + timedelta(hours=25))

    def test_touch_updates_last_seen(self):
        session = make_session()
        seen_at = NOW + timedelta(minutes=30)
        session.touch(seen_at)
        assert session.last_seen_at == seen_at
        assert session.version == 2
