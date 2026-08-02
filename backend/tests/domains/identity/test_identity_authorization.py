from __future__ import annotations

import pytest

from app.domains.identity.authorization import (
    AuthorizationContext,
    AuthorizationDecision,
    AuthorizationFailure,
    AuthorizationResult,
    CompositeOperator,
    CompositePolicy,
    PolicyEvaluator,
    RequireAllPermissions,
    RequireAnyPermission,
    RequirePermission,
    RequireRole,
    RequireSystemRole,
    RequireTenant,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.current_user import AnonymousIdentity, SystemIdentity
from app.domains.shared.identifier import UserId

READ = PermissionCode(value="teaching.record_attendance")
WRITE = PermissionCode(value="teaching.update_lesson")
PAY = PermissionCode(value="finance.pay_invoice")


def principal(
    *,
    user_id: str = "u-1",
    tenant_id: str | None = None,
    is_system: bool = False,
    authenticated: bool = True,
) -> AnonymousIdentity:
    return AnonymousIdentity(
        user_id=UserId(user_id) if user_id is not None else None,
        roles=frozenset(),
        permissions=frozenset(),
        tenant_id=tenant_id,
        is_authenticated=authenticated,
        is_system=is_system,
    )


def context(
    *,
    is_system: bool = False,
    is_super_admin: bool = False,
    permissions: frozenset[PermissionCode] = frozenset(),
    roles: frozenset[str] = frozenset(),
    tenant_id: str | None = None,
    resource_owner_tenant_id: str | None = None,
    anonymous: bool = False,
) -> AuthorizationContext:
    return AuthorizationContext(
        principal=principal(
            user_id=None if anonymous else "u-1",
            tenant_id=tenant_id,
            is_system=is_system,
            authenticated=not anonymous,
        ),
        permissions=permissions,
        roles=roles,
        tenant_id=tenant_id,
        is_system=is_system,
        is_super_admin=is_super_admin,
        resource_owner_tenant_id=resource_owner_tenant_id,
    )


class TestAuthorizationDecision:
    def test_enum_values(self):
        assert AuthorizationDecision.ALLOW.value == "allow"
        assert AuthorizationDecision.DENY.value == "deny"

    def test_result_allow(self):
        result = AuthorizationResult.allow()
        assert result.is_allowed is True
        assert result.is_denied is False
        assert result.failure is None

    def test_result_deny_carries_failure(self):
        failure = AuthorizationFailure(
            code="PERMISSION_REQUIRED", message="denied", policy="RequirePermission"
        )
        result = AuthorizationResult.deny(failure)
        assert result.is_allowed is False
        assert result.is_denied is True
        assert result.failure is failure

    def test_deny_without_failure(self):
        assert AuthorizationResult.deny().failure is None


class TestRequireRole:
    def test_allows_when_role_held(self):
        ctx = context(roles=frozenset({"teacher"}))
        assert RequireRole("teacher").evaluate(ctx) is AuthorizationDecision.ALLOW

    def test_denies_when_role_not_held(self):
        ctx = context(roles=frozenset({"admin"}))
        assert RequireRole("teacher").evaluate(ctx) is AuthorizationDecision.DENY

    def test_denies_anonymous(self):
        assert (
            RequireRole("teacher").evaluate(context(anonymous=True))
            is AuthorizationDecision.DENY
        )

    def test_super_admin_bypasses(self):
        assert (
            RequireRole("teacher").evaluate(context(is_super_admin=True))
            is AuthorizationDecision.ALLOW
        )

    def test_empty_role_names_rejected(self):
        with pytest.raises(Exception):
            RequireRole()


class TestRequirePermission:
    def test_allows_when_all_codes_held(self):
        ctx = context(permissions=frozenset({READ, WRITE}))
        assert RequirePermission(READ, WRITE).evaluate(ctx) is AuthorizationDecision.ALLOW

    def test_denies_when_partial(self):
        ctx = context(permissions=frozenset({READ}))
        assert RequirePermission(READ, WRITE).evaluate(ctx) is AuthorizationDecision.DENY

    def test_denies_when_none(self):
        assert (
            RequirePermission(READ).evaluate(context())
            is AuthorizationDecision.DENY
        )

    def test_super_admin_bypasses(self):
        assert (
            RequirePermission(READ).evaluate(context(is_super_admin=True))
            is AuthorizationDecision.ALLOW
        )

    def test_denies_anonymous(self):
        assert (
            RequirePermission(READ).evaluate(context(anonymous=True))
            is AuthorizationDecision.DENY
        )

    def test_empty_codes_rejected(self):
        with pytest.raises(Exception):
            RequirePermission()


class TestRequireAnyPermission:
    def test_allows_when_any_held(self):
        ctx = context(permissions=frozenset({WRITE}))
        assert RequireAnyPermission(READ, WRITE).evaluate(ctx) is AuthorizationDecision.ALLOW

    def test_denies_when_none_held(self):
        ctx = context(permissions=frozenset({PAY}))
        assert RequireAnyPermission(READ, WRITE).evaluate(ctx) is AuthorizationDecision.DENY

    def test_super_admin_bypasses(self):
        assert (
            RequireAnyPermission(READ).evaluate(context(is_super_admin=True))
            is AuthorizationDecision.ALLOW
        )


class TestRequireAllPermissions:
    def test_allows_when_all_held(self):
        ctx = context(permissions=frozenset({READ, WRITE}))
        assert (
            RequireAllPermissions(READ, WRITE).evaluate(ctx)
            is AuthorizationDecision.ALLOW
        )

    def test_denies_when_partial(self):
        ctx = context(permissions=frozenset({READ}))
        assert (
            RequireAllPermissions(READ, WRITE).evaluate(ctx)
            is AuthorizationDecision.DENY
        )


class TestRequireTenant:
    def test_allows_when_active_tenant_matches(self):
        assert (
            RequireTenant("school-a").evaluate(context(tenant_id="school-a"))
            is AuthorizationDecision.ALLOW
        )

    def test_denies_when_active_tenant_differs(self):
        assert (
            RequireTenant("school-a").evaluate(context(tenant_id="school-b"))
            is AuthorizationDecision.DENY
        )

    def test_denies_when_no_active_tenant(self):
        assert (
            RequireTenant("school-a").evaluate(context())
            is AuthorizationDecision.DENY
        )

    def test_resource_owned_by_other_tenant_denied(self):
        ctx = context(
            tenant_id="school-a", resource_owner_tenant_id="school-b"
        )
        assert RequireTenant("school-a").evaluate(ctx) is AuthorizationDecision.DENY

    def test_resource_in_same_tenant_allowed(self):
        ctx = context(
            tenant_id="school-a", resource_owner_tenant_id="school-a"
        )
        assert RequireTenant("school-a").evaluate(ctx) is AuthorizationDecision.ALLOW

    def test_resource_scope_waived_for_super_admin(self):
        ctx = context(
            tenant_id="school-a",
            resource_owner_tenant_id="school-b",
            is_super_admin=True,
        )
        assert RequireTenant("school-a").evaluate(ctx) is AuthorizationDecision.ALLOW

    def test_super_admin_active_tenant_still_enforced(self):
        ctx = context(tenant_id="school-a", is_super_admin=True)
        assert RequireTenant("school-b").evaluate(ctx) is AuthorizationDecision.DENY


class TestRequireSystemRole:
    def test_allows_super_admin(self):
        assert (
            RequireSystemRole("sys_admin").evaluate(context(is_super_admin=True))
            is AuthorizationDecision.ALLOW
        )

    def test_allows_named_system_role(self):
        assert (
            RequireSystemRole("sys_admin").evaluate(context(roles=frozenset({"sys_admin"})))
            is AuthorizationDecision.ALLOW
        )

    def test_denies_when_neither(self):
        assert (
            RequireSystemRole("sys_admin").evaluate(context(roles=frozenset({"teacher"})))
            is AuthorizationDecision.DENY
        )

    def test_system_identity_is_not_implicitly_privileged(self):
        """Refinement #4: is_system alone grants no system-role authority."""
        assert (
            RequireSystemRole("sys_admin").evaluate(context(is_system=True))
            is AuthorizationDecision.DENY
        )


class TestSystemIdentityVsSuperAdmin:
    """Refinement #4 — a system/background identity is NOT a super admin."""

    def test_system_flag_alone_never_bypasses_permissions(self):
        ctx = context(is_system=True, is_super_admin=False)
        assert RequirePermission(READ).evaluate(ctx) is AuthorizationDecision.DENY
        assert RequireRole("admin").evaluate(ctx) is AuthorizationDecision.DENY

    def test_super_admin_flag_is_the_only_bypass(self):
        ctx = context(is_super_admin=True)
        assert RequirePermission(READ).evaluate(ctx) is AuthorizationDecision.ALLOW
        assert RequireRole("anything").evaluate(ctx) is AuthorizationDecision.ALLOW

    def test_system_identity_with_real_role_evaluates_by_that_role(self):
        ctx = context(is_system=True, roles=frozenset({"teacher"}))
        assert RequireRole("teacher").evaluate(ctx) is AuthorizationDecision.ALLOW
        assert RequireRole("admin").evaluate(ctx) is AuthorizationDecision.DENY


class TestCompositePolicy:
    def test_and_allows_when_all_pass(self):
        ctx = context(permissions=frozenset({READ}), roles=frozenset({"teacher"}))
        policy = CompositePolicy(
            CompositeOperator.AND, RequirePermission(READ), RequireRole("teacher")
        )
        assert policy.evaluate(ctx) is AuthorizationDecision.ALLOW

    def test_and_denies_when_one_fails(self):
        ctx = context(permissions=frozenset({READ}), roles=frozenset({"admin"}))
        policy = CompositePolicy(
            CompositeOperator.AND, RequirePermission(READ), RequireRole("teacher")
        )
        assert policy.evaluate(ctx) is AuthorizationDecision.DENY

    def test_or_allows_when_any_passes(self):
        ctx = context(permissions=frozenset({READ}), roles=frozenset({"admin"}))
        policy = CompositePolicy(
            CompositeOperator.OR, RequirePermission(WRITE), RequireRole("teacher")
        )
        assert policy.evaluate(ctx) is AuthorizationDecision.DENY
        policy_any = CompositePolicy(
            CompositeOperator.OR, RequirePermission(READ), RequireRole("teacher")
        )
        assert policy_any.evaluate(ctx) is AuthorizationDecision.ALLOW

    def test_empty_policies_rejected(self):
        with pytest.raises(Exception):
            CompositePolicy(CompositeOperator.AND)

    def test_permission_and_tenant_composition(self):
        ctx = context(
            permissions=frozenset({READ}),
            tenant_id="school-a",
            resource_owner_tenant_id="school-b",
        )
        policy = CompositePolicy(
            CompositeOperator.AND,
            RequirePermission(READ),
            RequireTenant("school-a"),
        )
        assert policy.evaluate(ctx) is AuthorizationDecision.DENY


class TestPolicyEvaluator:
    def test_allow_maps_to_allowed_result(self):
        ctx = context(permissions=frozenset({READ}))
        result = PolicyEvaluator().evaluate(RequirePermission(READ), ctx)
        assert result.is_allowed is True
        assert result.failure is None

    def test_deny_maps_to_failure_with_policy_code(self):
        ctx = context(permissions=frozenset())
        result = PolicyEvaluator().evaluate(RequirePermission(READ), ctx)
        assert result.is_denied is True
        assert result.failure is not None
        assert result.failure.code == "PERMISSION_REQUIRED"
        assert result.failure.policy == "RequirePermission"

    def test_deny_message_names_policy(self):
        ctx = context(roles=frozenset({"teacher"}))
        result = PolicyEvaluator().evaluate(RequireRole("admin"), ctx)
        assert result.is_denied is True
        assert "RequireRole" in result.failure.message


class TestSystemIdentityConstruction:
    def test_shared_system_identity_reports_system(self):
        identity = SystemIdentity()
        assert identity.is_system is True
        # The frozen kernel's convenience bypass is NOT used by the engine;
        # policies evaluate the resolved context instead (see SystemIdentityVsSuperAdmin).
        assert identity.has_permission("anything") is True
