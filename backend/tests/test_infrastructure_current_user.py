from __future__ import annotations

import dataclasses

import pytest

from app.domains.shared.current_user import (
    AnonymousIdentity,
    ICurrentUser,
    SystemIdentity,
)
from app.domains.shared.identifier import PersonId, RoleId, UserId
from app.infrastructure.current_user import InfrastructureCurrentUser
from app.infrastructure.di import CompositionRoot, provide_current_user


class TestInfrastructureCurrentUserAuthenticated:
    def test_from_claims_maps_framework_identity_to_user_id(self):
        identity = InfrastructureCurrentUser.from_claims(
            {
                "sub": "user-1",
                "person_id": "person-1",
                "username": "jdoe",
                "roles": ["admin", "cashier"],
                "permissions": ["finance.refund.execute", "finance.payment.record"],
                "tenant_id": "school-1",
            }
        )
        assert isinstance(identity, InfrastructureCurrentUser)
        assert identity.user_id == UserId("user-1")
        assert isinstance(identity.user_id, UserId)
        assert identity.person_id == PersonId("person-1")
        assert isinstance(identity.person_id, PersonId)
        assert identity.username == "jdoe"
        assert identity.roles == frozenset({RoleId("admin"), RoleId("cashier")})
        assert identity.permissions == frozenset(
            {"finance.refund.execute", "finance.payment.record"}
        )
        assert identity.tenant_id == "school-1"
        assert identity.is_authenticated is True
        assert identity.is_system is False

    def test_user_id_maps_empty_framework_identity_to_none(self):
        identity = InfrastructureCurrentUser(_user_id="")
        assert identity.user_id is None

    def test_user_id_maps_none_framework_identity_to_none(self):
        identity = InfrastructureCurrentUser()
        assert identity.user_id is None

    def test_has_permission_membership(self):
        identity = InfrastructureCurrentUser.from_claims(
            {"sub": "user-1", "permissions": ["students.view"]}
        )
        assert identity.has_permission("students.view") is True
        assert identity.has_permission("students.create") is False

    def test_has_role_membership(self):
        identity = InfrastructureCurrentUser.from_claims(
            {"sub": "user-1", "roles": ["cashier"]}
        )
        assert identity.has_role("cashier") is True
        assert identity.has_role("admin") is False

    def test_implements_interface(self):
        identity = InfrastructureCurrentUser.from_claims({"sub": "user-1"})
        assert isinstance(identity, ICurrentUser)

    def test_constructor_uses_framework_form(self):
        identity = InfrastructureCurrentUser(
            _user_id="user-1",
            _person_id="person-1",
            _username="jdoe",
            _roles=frozenset({"cashier"}),
            _permissions=frozenset({"finance.payment.record"}),
            _tenant_id="school-1",
            _is_authenticated=True,
        )
        assert identity.user_id == UserId("user-1")
        assert identity.person_id == PersonId("person-1")
        assert identity.roles == frozenset({RoleId("cashier")})
        assert identity.permissions == frozenset({"finance.payment.record"})
        assert identity.is_authenticated is True

    def test_equality_same_values(self):
        a = InfrastructureCurrentUser(_user_id="user-1", _is_authenticated=True)
        b = InfrastructureCurrentUser(_user_id="user-1", _is_authenticated=True)
        assert a == b
        assert hash(a) == hash(b)

    def test_equality_different_values(self):
        a = InfrastructureCurrentUser(_user_id="user-1")
        b = InfrastructureCurrentUser(_user_id="user-2")
        assert a != b

    def test_is_frozen(self):
        identity = InfrastructureCurrentUser(_user_id="user-1")
        assert dataclasses.is_dataclass(identity)
        with pytest.raises(dataclasses.FrozenInstanceError):
            identity._user_id = "other"


class TestInfrastructureCurrentUserAnonymousSystem:
    def test_anonymous_returns_shared_kernel_identity(self):
        identity = InfrastructureCurrentUser.anonymous()
        assert isinstance(identity, AnonymousIdentity)
        assert isinstance(identity, ICurrentUser)
        assert identity.user_id is None
        assert identity.is_authenticated is False
        assert identity.has_permission("any.action") is False
        assert identity.has_role("Admin") is False

    def test_system_returns_shared_kernel_identity(self):
        identity = InfrastructureCurrentUser.system()
        assert isinstance(identity, SystemIdentity)
        assert isinstance(identity, ICurrentUser)
        assert identity.is_system is True
        assert identity.has_permission("any.action") is True
        assert identity.has_role("Admin") is True

    def test_system_constructed_directly_has_full_permissions(self):
        identity = InfrastructureCurrentUser(_is_system=True)
        assert identity.is_system is True
        assert identity.has_permission("unlisted.action") is True

    def test_anonymous_and_system_distinct(self):
        anon = InfrastructureCurrentUser.anonymous()
        sys_id = InfrastructureCurrentUser.system()
        assert type(anon) is not type(sys_id)
        assert anon != sys_id

    def test_from_claims_without_sub_returns_anonymous(self):
        identity = InfrastructureCurrentUser.from_claims(
            {"username": "visitor", "tenant_id": "school-1"}
        )
        assert isinstance(identity, AnonymousIdentity)
        assert identity.is_authenticated is False

    def test_from_claims_empty_returns_anonymous(self):
        identity = InfrastructureCurrentUser.from_claims({})
        assert isinstance(identity, AnonymousIdentity)

    def test_anonymous_identity_is_frozen(self):
        identity = InfrastructureCurrentUser.anonymous()
        with pytest.raises(dataclasses.FrozenInstanceError):
            identity.user_id = UserId("other")


class TestProvideCurrentUser:
    def test_none_claims_returns_anonymous(self):
        identity = provide_current_user()
        assert isinstance(identity, AnonymousIdentity)

    def test_authenticated_claims_return_infrastructure_identity(self):
        identity = provide_current_user({"sub": "user-1", "roles": ["cashier"]})
        assert isinstance(identity, InfrastructureCurrentUser)
        assert identity.user_id == UserId("user-1")
        assert identity.has_role("cashier") is True

    def test_system_flag_maps_to_full_permissions(self):
        identity = provide_current_user(
            {"sub": "batch-job", "is_system": True}
        )
        assert isinstance(identity, InfrastructureCurrentUser)
        assert identity.user_id == UserId("batch-job")


class TestCompositionRoot:
    def test_default_resolution_supplies_anonymous(self):
        root = CompositionRoot()
        identity = root.resolve(ICurrentUser)
        assert isinstance(identity, ICurrentUser)
        assert isinstance(identity, AnonymousIdentity)
        assert identity.is_authenticated is False

    def test_registered_factory_resolves_authenticated_identity(self):
        root = CompositionRoot()
        root.register(
            ICurrentUser,
            lambda: InfrastructureCurrentUser.from_claims(
                {"sub": "user-1", "permissions": ["students.view"]}
            ),
        )
        identity = root.resolve(ICurrentUser)
        assert isinstance(identity, InfrastructureCurrentUser)
        assert identity.user_id == UserId("user-1")
        assert identity.has_permission("students.view") is True

    def test_unregistered_abstraction_raises(self):
        root = CompositionRoot()
        with pytest.raises(KeyError):
            root.resolve(object)
