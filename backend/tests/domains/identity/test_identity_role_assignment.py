from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.events.identity_events import RoleAssigned, RoleRevoked
from app.domains.identity.exceptions.identity_exceptions import (
    InvalidRoleAssignmentWindowError,
    RoleAssignmentAlreadyRevokedError,
)
from app.domains.identity.identifiers import RoleAssignmentId
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.identifier import RoleId, UserId

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
AUDIT = AuditInfo(created_at=NOW)
USER_ID = UserId("user-1")
ROLE_ID = RoleId("role-1")


def make_assignment(**overrides):
    params = dict(
        user_id=USER_ID,
        role_id=ROLE_ID,
        tenant_id=None,
        valid_from=None,
        valid_until=None,
        audit_info=AUDIT,
        assignment_id=RoleAssignmentId("assign-1"),
        now=NOW,
    )
    params.update(overrides)
    return RoleAssignment.create(**params)


class TestRoleAssignmentCreation:
    def test_create_records_role_assigned_event(self):
        assignment = make_assignment()
        events = assignment.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, RoleAssigned)
        assert event.assignment_id == "assign-1"
        assert event.user_id == "user-1"
        assert event.role_id == "role-1"
        assert event.aggregate_type == "RoleAssignment"

    def test_create_holds_references(self):
        assignment = make_assignment()
        assert assignment.user_id == USER_ID
        assert assignment.role_id == ROLE_ID
        assert assignment.version == 1

    def test_identity_by_id(self):
        assert make_assignment().id == make_assignment().id
        assert make_assignment(assignment_id=RoleAssignmentId("a")).id == RoleAssignmentId("a")
        assert make_assignment(assignment_id=RoleAssignmentId("a")).id != RoleAssignmentId("b")

    def test_null_user_rejected(self):
        with pytest.raises(Exception):
            make_assignment(user_id=None)

    def test_null_role_rejected(self):
        with pytest.raises(Exception):
            make_assignment(role_id=None)


class TestRoleAssignmentWindow:
    def test_inverted_window_rejected(self):
        with pytest.raises(InvalidRoleAssignmentWindowError):
            make_assignment(
                valid_from=NOW + timedelta(days=30),
                valid_until=NOW + timedelta(days=1),
            )

    def test_equal_boundaries_rejected(self):
        with pytest.raises(InvalidRoleAssignmentWindowError):
            make_assignment(valid_from=NOW, valid_until=NOW)

    def test_open_window_active(self):
        assignment = make_assignment()
        assert assignment.is_active_at(NOW + timedelta(days=365)) is True

    def test_active_within_window(self):
        assignment = make_assignment(
            valid_from=NOW + timedelta(days=1),
            valid_until=NOW + timedelta(days=30),
        )
        assert assignment.is_active_at(NOW + timedelta(days=15)) is True

    def test_inactive_before_start(self):
        assignment = make_assignment(valid_from=NOW + timedelta(days=1))
        assert assignment.is_active_at(NOW) is False

    def test_inactive_after_end(self):
        assignment = make_assignment(valid_until=NOW + timedelta(days=30))
        assert assignment.is_active_at(NOW + timedelta(days=31)) is False
        assert assignment.is_expired_at(NOW + timedelta(days=31)) is True

    def test_not_expired_within_window(self):
        assignment = make_assignment(valid_until=NOW + timedelta(days=30))
        assert assignment.is_expired_at(NOW + timedelta(days=29)) is False


class TestRoleAssignmentRevocation:
    def test_revoke_records_event(self):
        assignment = make_assignment()
        revoked_at = NOW + timedelta(days=10)
        assignment.revoke(revoked_at)
        assert assignment.revoked_at == revoked_at
        assert assignment.version == 2
        events = assignment.pull_events()
        assert isinstance(events[1], RoleRevoked)
        assert events[1].user_id == "user-1"
        assert events[1].role_id == "role-1"

    def test_double_revoke_rejected(self):
        assignment = make_assignment()
        assignment.revoke(NOW + timedelta(days=1))
        with pytest.raises(RoleAssignmentAlreadyRevokedError):
            assignment.revoke(NOW + timedelta(days=2))

    def test_revoked_assignment_inactive(self):
        assignment = make_assignment()
        assignment.revoke(NOW + timedelta(days=1))
        assert assignment.is_active_at(NOW + timedelta(days=2)) is False
        assert assignment.is_expired_at(NOW + timedelta(days=2)) is False
