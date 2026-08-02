from __future__ import annotations

import pytest

from app.domains.shared.current_user import (
    AnonymousIdentity,
    ICurrentUser,
    SystemIdentity,
)
from app.domains.shared.identifier import PersonId, RoleId, UserId


class TestAnonymousIdentity:
    def test_default_anonymous(self):
        identity = AnonymousIdentity()
        assert identity.user_id is None
        assert identity.person_id is None
        assert identity.username is None
        assert identity.roles == frozenset()
        assert identity.permissions == frozenset()
        assert identity.tenant_id is None
        assert identity.is_authenticated is False
        assert identity.is_system is False

    def test_has_permission_always_false(self):
        identity = AnonymousIdentity()
        assert identity.has_permission("any.action") is False
        assert identity.has_permission("") is False

    def test_has_role_always_false(self):
        identity = AnonymousIdentity()
        assert identity.has_role("Admin") is False
        assert identity.has_role("") is False

    def test_implements_interface(self):
        identity = AnonymousIdentity()
        assert isinstance(identity, ICurrentUser)

    def test_is_frozen(self):
        import dataclasses
        identity = AnonymousIdentity()
        assert dataclasses.is_dataclass(identity)
        with pytest.raises(dataclasses.FrozenInstanceError):
            identity.user_id = UserId("other")

    def test_equality_same_values(self):
        a = AnonymousIdentity()
        b = AnonymousIdentity()
        assert a == b
        assert hash(a) == hash(b)

    def test_equality_different_values(self):
        uid = UserId("user-1")
        pid = PersonId("person-1")
        a = AnonymousIdentity()
        b = AnonymousIdentity(user_id=uid, person_id=pid)
        assert a != b

    def test_custom_anonymous_fields(self):
        identity = AnonymousIdentity(
            user_id=UserId("test-user"),
            person_id=PersonId("test-person"),
            username="test",
            tenant_id="school-1",
        )
        assert identity.user_id == UserId("test-user")
        assert identity.person_id == PersonId("test-person")
        assert identity.username == "test"
        assert identity.tenant_id == "school-1"
        assert identity.is_authenticated is False

    def test_anonymous_with_roles_does_not_affect_auth(self):
        role = RoleId("student")
        identity = AnonymousIdentity(roles=frozenset({role}))
        assert identity.roles == frozenset({role})
        assert identity.is_authenticated is False
        assert identity.has_permission("any") is False


class TestSystemIdentity:
    def test_default_system(self):
        identity = SystemIdentity()
        assert identity.user_id is None
        assert identity.person_id is None
        assert identity.username == "system"
        assert identity.roles == frozenset()
        assert identity.permissions == frozenset()
        assert identity.tenant_id is None
        assert identity.is_authenticated is False
        assert identity.is_system is True

    def test_has_permission_always_true(self):
        identity = SystemIdentity()
        assert identity.has_permission("any.action") is True
        assert identity.has_permission("") is True
        assert identity.has_permission("finance.refund.execute") is True

    def test_has_role_always_true(self):
        identity = SystemIdentity()
        assert identity.has_role("Admin") is True
        assert identity.has_role("SuperAdmin") is True
        assert identity.has_role("") is True

    def test_implements_interface(self):
        identity = SystemIdentity()
        assert isinstance(identity, ICurrentUser)

    def test_is_frozen(self):
        import dataclasses
        identity = SystemIdentity()
        assert dataclasses.is_dataclass(identity)
        with pytest.raises(dataclasses.FrozenInstanceError):
            identity.username = "other"

    def test_equality_same_values(self):
        a = SystemIdentity()
        b = SystemIdentity()
        assert a == b
        assert hash(a) == hash(b)

    def test_equality_different_values(self):
        a = SystemIdentity()
        b = SystemIdentity(username="system-bg")
        assert a != b

    def test_custom_system_fields(self):
        identity = SystemIdentity(
            user_id=UserId("system-agent"),
            tenant_id="all-schools",
            username="batch-job",
        )
        assert identity.user_id == UserId("system-agent")
        assert identity.tenant_id == "all-schools"
        assert identity.username == "batch-job"
        assert identity.is_system is True

    def test_system_identity_with_roles(self):
        role = RoleId("admin")
        identity = SystemIdentity(roles=frozenset({role}))
        assert identity.roles == frozenset({role})
        assert identity.has_permission("any") is True


class TestICurrentUserProtocol:
    def test_anonymous_and_system_are_distinct_types(self):
        anon = AnonymousIdentity()
        sys_id = SystemIdentity()
        assert type(anon) is not type(sys_id)
        assert isinstance(anon, ICurrentUser)
        assert isinstance(sys_id, ICurrentUser)

    def test_anonymous_and_system_are_not_equal(self):
        assert AnonymousIdentity() != SystemIdentity()

    def test_polymorphic_has_permission(self):
        identities: list[ICurrentUser] = [AnonymousIdentity(), SystemIdentity()]
        assert identities[0].has_permission("test") is False
        assert identities[1].has_permission("test") is True

    def test_polymorphic_has_role(self):
        identities: list[ICurrentUser] = [AnonymousIdentity(), SystemIdentity()]
        assert identities[0].has_role("Admin") is False
        assert identities[1].has_role("Admin") is True

    def test_polymorphic_is_authenticated(self):
        identities: list[ICurrentUser] = [AnonymousIdentity(), SystemIdentity()]
        assert identities[0].is_authenticated is False
        assert identities[1].is_authenticated is False

    def test_polymorphic_is_system(self):
        identities: list[ICurrentUser] = [AnonymousIdentity(), SystemIdentity()]
        assert identities[0].is_system is False
        assert identities[1].is_system is True
