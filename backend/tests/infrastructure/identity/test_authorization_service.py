from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.domains.identity.authorization import (
    SUPER_ADMIN_ROLE_NAME,
    RequirePermission,
    RequireSystemRole,
    RequireTenant,
)
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.user import User
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from app.infrastructure.current_user import InfrastructureCurrentUser
from app.infrastructure.identity import (
    AuthorizationService,
    ClaimTenantResolver,
    RepositoryEffectivePermissionProvider,
    RepositoryRoleResolver,
)

READ = PermissionCode(value="teaching.record_attendance")
WRITE = PermissionCode(value="teaching.update_lesson")
PAY = PermissionCode(value="finance.pay_invoice")

SCHOOL_A = "school-a"
SCHOOL_B = "school-b"


@pytest.fixture
def authorization_context(session, user_repo, role_repo, role_assignment_repo):
    """A NORMAL user: teacher @school-a (READ) and cashier @school-b (PAY).
    No global role — the user is deliberately NOT a super admin."""
    now = datetime.now(timezone.utc)
    audit = AuditInfo(created_at=now)

    user = User.create(email=Email(value="authz@example.com"), audit_info=audit)
    user_repo.add(user)

    teacher = Role.create(name="teacher", tenant_id=SCHOOL_A, audit_info=audit)
    teacher.add_permission(READ)
    role_repo.add(teacher)

    cashier = Role.create(name="cashier", tenant_id=SCHOOL_B, audit_info=audit)
    cashier.add_permission(PAY)
    role_repo.add(cashier)

    role_assignment_repo.add(
        RoleAssignment.create(
            user_id=user.id, role_id=teacher.id, tenant_id=SCHOOL_A, audit_info=audit
        )
    )
    role_assignment_repo.add(
        RoleAssignment.create(
            user_id=user.id, role_id=cashier.id, tenant_id=SCHOOL_B, audit_info=audit
        )
    )
    session.flush()

    provider = RepositoryEffectivePermissionProvider(role_assignment_repo, role_repo)
    role_resolver = RepositoryRoleResolver(role_assignment_repo, role_repo)
    service = AuthorizationService(provider, role_resolver, ClaimTenantResolver())
    return service, user


def grant_super_admin(session, role_repo, role_assignment_repo, user_id) -> None:
    """Add a global (tenant_id NULL) super-admin role assignment."""
    now = datetime.now(timezone.utc)
    audit = AuditInfo(created_at=now)
    role = Role.create(
        name=SUPER_ADMIN_ROLE_NAME, tenant_id=None, is_system=True, audit_info=audit
    )
    role.add_permission(PAY)
    role_repo.add(role)
    role_assignment_repo.add(
        RoleAssignment.create(
            user_id=user_id, role_id=role.id, tenant_id=None, audit_info=audit
        )
    )
    session.flush()


def principal(user_id: str, tenant_id: str | None) -> InfrastructureCurrentUser:
    return InfrastructureCurrentUser.from_claims(
        {"sub": user_id, "tenant_id": tenant_id}
    )


class TestEffectivePermissions:
    def test_scoped_to_active_tenant(self, authorization_context):
        service, user = authorization_context
        codes = {str(c) for c in service.effective_permissions(principal(str(user.id), SCHOOL_A))}
        assert codes == {str(READ)}
        codes_b = {str(c) for c in service.effective_permissions(principal(str(user.id), SCHOOL_B))}
        assert codes_b == {str(PAY)}

    def test_global_role_applies_in_every_tenant(
        self, authorization_context, session, role_repo, role_assignment_repo
    ):
        service, user = authorization_context
        grant_super_admin(session, role_repo, role_assignment_repo, user.id)
        codes = {str(c) for c in service.effective_permissions(principal(str(user.id), SCHOOL_A))}
        assert codes == {str(READ), str(PAY)}

    def test_anonymous_has_no_permissions(self, authorization_context):
        service, _user = authorization_context
        assert service.effective_permissions(principal("nobody", None)) == frozenset()


class TestPermissionChecks:
    def test_allows_tenant_permission(self, authorization_context):
        service, user = authorization_context
        assert service.check_permission(principal(str(user.id), SCHOOL_A), READ) is True

    def test_denies_permission_outside_active_tenant(self, authorization_context):
        service, user = authorization_context
        assert service.check_permission(principal(str(user.id), SCHOOL_B), READ) is False

    def test_cross_tenant_resource_denied_for_normal_user(self, authorization_context):
        service, user = authorization_context
        assert (
            service.check_permission(
                principal(str(user.id), SCHOOL_A), PAY, resource_owner_tenant_id=SCHOOL_B
            )
            is False
        )

    def test_cross_tenant_resource_allowed_for_super_admin(
        self, authorization_context, session, role_repo, role_assignment_repo
    ):
        service, user = authorization_context
        grant_super_admin(session, role_repo, role_assignment_repo, user.id)
        assert (
            service.check_permission(
                principal(str(user.id), SCHOOL_A), PAY, resource_owner_tenant_id=SCHOOL_B
            )
            is True
        )


class TestRoleChecks:
    def test_has_role_within_tenant(self, authorization_context):
        service, user = authorization_context
        assert service.has_role(principal(str(user.id), SCHOOL_A), "teacher") is True

    def test_denies_role_not_held_in_tenant(self, authorization_context):
        service, user = authorization_context
        assert service.has_role(principal(str(user.id), SCHOOL_A), "cashier") is False
        assert service.has_role(principal(str(user.id), SCHOOL_B), "teacher") is False

    def test_super_admin_role_present_everywhere(
        self, authorization_context, session, role_repo, role_assignment_repo
    ):
        service, user = authorization_context
        grant_super_admin(session, role_repo, role_assignment_repo, user.id)
        assert (
            service.has_role(principal(str(user.id), SCHOOL_B), SUPER_ADMIN_ROLE_NAME)
            is True
        )


class TestPolicyEvaluation:
    def test_authorize_allows_matching_tenant(self, authorization_context):
        service, user = authorization_context
        assert (
            service.authorize(principal(str(user.id), SCHOOL_A), RequireTenant(SCHOOL_A))
            .is_allowed
            is True
        )

    def test_authorize_denies_other_tenant(self, authorization_context):
        service, user = authorization_context
        result = service.authorize(principal(str(user.id), SCHOOL_A), RequireTenant(SCHOOL_B))
        assert result.is_allowed is False
        assert result.failure is not None
        assert result.failure.code == "TENANT_MISMATCH"

    def test_authorize_denies_missing_permission(self, authorization_context):
        service, user = authorization_context
        result = service.authorize(principal(str(user.id), SCHOOL_A), RequirePermission(WRITE))
        assert result.is_allowed is False
        assert result.failure.code == "PERMISSION_REQUIRED"

    def test_authorize_denies_system_role_for_normal_user(self, authorization_context):
        service, user = authorization_context
        result = service.authorize(
            principal(str(user.id), SCHOOL_A), RequireSystemRole("sys_admin")
        )
        assert result.is_allowed is False

    def test_authorize_allows_system_role_for_super_admin(
        self, authorization_context, session, role_repo, role_assignment_repo
    ):
        service, user = authorization_context
        grant_super_admin(session, role_repo, role_assignment_repo, user.id)
        assert (
            service.authorize(
                principal(str(user.id), SCHOOL_A),
                RequireSystemRole(SUPER_ADMIN_ROLE_NAME),
            ).is_allowed
            is True
        )

    def test_resource_scope_denied_in_authorize(self, authorization_context):
        service, user = authorization_context
        result = service.authorize(
            principal(str(user.id), SCHOOL_A),
            RequireTenant(SCHOOL_A),
            resource_owner_tenant_id=SCHOOL_B,
        )
        assert result.is_allowed is False

    def test_generic_resource_fields_accepted(self, authorization_context):
        service, user = authorization_context
        result = service.authorize(
            principal(str(user.id), SCHOOL_A),
            RequirePermission(READ),
            resource_id="lesson-42",
            resource_type="Lesson",
        )
        assert result.is_allowed is True
