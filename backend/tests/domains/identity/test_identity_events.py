from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.domains.identity.events.identity_events import (
    PasswordChanged,
    RoleAssigned,
    RoleRevoked,
    SessionCreated,
    SessionExpired,
    SessionRevoked,
    UserActivated,
    UserCreated,
    UserDisabled,
    UserLocked,
    UserReactivated,
    UserTerminated,
    UserUnlocked,
)
from app.domains.shared.domain_event import DomainEvent

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)

ALL_EVENTS = [
    (UserCreated, dict(user_id="u1", email="a@b.com")),
    (UserActivated, dict(user_id="u1")),
    (UserDisabled, dict(user_id="u1")),
    (UserReactivated, dict(user_id="u1")),
    (UserLocked, dict(user_id="u1")),
    (UserUnlocked, dict(user_id="u1")),
    (UserTerminated, dict(user_id="u1")),
    (PasswordChanged, dict(user_id="u1", password_version=2)),
    (RoleAssigned, dict(assignment_id="a1", user_id="u1", role_id="r1")),
    (RoleRevoked, dict(assignment_id="a1", user_id="u1", role_id="r1")),
    (SessionCreated, dict(session_id="s1", user_id="u1", issued_at=NOW, expires_at=NOW)),
    (SessionRevoked, dict(session_id="s1", user_id="u1")),
    (SessionExpired, dict(session_id="s1", user_id="u1")),
]


class TestIdentityEvents:
    @pytest.mark.parametrize("event_cls,payload", ALL_EVENTS)
    def test_all_events_are_domain_events(self, event_cls, payload):
        event = event_cls(aggregate_id="agg-1", aggregate_type="Identity", **payload)
        assert isinstance(event, DomainEvent)
        assert event.aggregate_id == "agg-1"
        assert event.aggregate_type == "Identity"

    @pytest.mark.parametrize("event_cls,payload", ALL_EVENTS)
    def test_all_events_are_frozen(self, event_cls, payload):
        event = event_cls(aggregate_id="agg-1", aggregate_type="Identity", **payload)
        with pytest.raises(Exception):
            event.aggregate_id = "changed"

    @pytest.mark.parametrize("event_cls,payload", ALL_EVENTS)
    def test_all_events_serialize_to_dict(self, event_cls, payload):
        event = event_cls(aggregate_id="agg-1", aggregate_type="Identity", **payload)
        data = event.to_dict()
        assert data["event_id"]
        assert data["aggregate_id"] == "agg-1"
        assert data["aggregate_type"] == "Identity"
        assert data["event_version"] == 1

    def test_payload_fields_preserved(self):
        event = UserCreated(
            aggregate_id="u1",
            aggregate_type="User",
            user_id="u1",
            email="student@example.com",
            username="alice",
            person_id="person-1",
        )
        assert event.email == "student@example.com"
        assert event.username == "alice"
        assert event.person_id == "person-1"

    def test_optional_reason_defaults_to_none(self):
        assert UserDisabled(aggregate_id="u1", aggregate_type="User", user_id="u1").reason is None

    def test_unique_event_ids(self):
        events = [
            UserActivated(aggregate_id="u1", aggregate_type="User", user_id="u1")
            for _ in range(5)
        ]
        assert len({e.event_id for e in events}) == 5

    def test_event_version_is_one(self):
        event = UserActivated(aggregate_id="u1", aggregate_type="User", user_id="u1")
        assert event.event_version == 1
