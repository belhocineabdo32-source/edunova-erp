from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.domains.identity.entities.role import Role
from app.domains.identity.exceptions.identity_exceptions import (
    DuplicatePermissionError,
    PermissionNotFoundError,
    SystemRoleProtectedError,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.identifier import RoleId

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
AUDIT = AuditInfo(created_at=NOW)
VIEW_PROGRAM = PermissionCode(value="student.program.read")
CREATE_PROGRAM = PermissionCode(value="student.program.create")


def make_role(**overrides):
    params = dict(
        name="Teacher",
        tenant_id=None,
        description="Teaches students",
        is_system=False,
        audit_info=AUDIT,
        role_id=RoleId("role-1"),
        now=NOW,
    )
    params.update(overrides)
    return Role.create(**params)


class TestRoleCreation:
    def test_create_defaults(self):
        role = make_role()
        assert role.name == "Teacher"
        assert role.is_system is False
        assert role.permissions == []
        assert role.version == 1

    def test_create_raises_no_event(self):
        assert make_role().pull_events() == []

    def test_empty_name_rejected(self):
        with pytest.raises(Exception):
            make_role(name="   ")

    def test_identity_equality_by_id(self):
        assert make_role() == make_role()
        assert make_role(role_id=RoleId("role-1")) != make_role(role_id=RoleId("role-2"))


class TestRolePermissions:
    def test_add_permission(self):
        role = make_role()
        role.add_permission(VIEW_PROGRAM)
        assert role.has_permission(VIEW_PROGRAM) is True
        assert role.version == 2

    def test_duplicate_permission_rejected(self):
        role = make_role()
        role.add_permission(VIEW_PROGRAM)
        with pytest.raises(DuplicatePermissionError):
            role.add_permission(VIEW_PROGRAM)

    def test_remove_permission(self):
        role = make_role()
        role.add_permission(VIEW_PROGRAM)
        role.remove_permission(VIEW_PROGRAM)
        assert role.has_permission(VIEW_PROGRAM) is False
        assert role.permissions == []

    def test_remove_missing_permission_raises(self):
        role = make_role()
        with pytest.raises(PermissionNotFoundError):
            role.remove_permission(VIEW_PROGRAM)

    def test_permission_codes_are_distinct_by_value(self):
        role = make_role()
        role.add_permission(VIEW_PROGRAM)
        role.add_permission(CREATE_PROGRAM)
        assert len(role.permissions) == 2
        assert role.has_permission(CREATE_PROGRAM) is True


class TestRoleSystemProtection:
    def test_system_role_rename_rejected(self):
        role = make_role(is_system=True)
        with pytest.raises(SystemRoleProtectedError):
            role.rename("Renamed")

    def test_system_role_delete_rejected(self):
        role = make_role(is_system=True)
        with pytest.raises(SystemRoleProtectedError):
            role.delete()

    def test_custom_role_rename(self):
        role = make_role()
        role.rename("Senior Teacher")
        assert role.name == "Senior Teacher"
        assert role.version == 2

    def test_custom_role_delete_increments_version(self):
        role = make_role()
        role.delete()
        assert role.version == 2
