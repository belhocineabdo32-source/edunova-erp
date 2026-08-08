"""TECH-003 P2 — login/refresh issue per-(user, tenant) snapshots.

Covers the ADR-027 §9.1 default-active-tenant fix: a fresh login carries the
active tenant, role NAMES, effective permissions and a snapshot version in
the issued token claims (previously ``tenant_id`` was None with no
permissions).
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.application.identity.services import LoginRequest
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.user import User
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from tests.infrastructure.identity.test_auth_service_fixtures import (
    make_config,
    make_hasher,
    make_role_assignment_repo,
    make_role_repo,
    make_service,
    make_session_repo,
    make_token_validator,
    make_user_repo,
    seed_user_with_password,
)

READ = PermissionCode(value="teaching.record_attendance")
WRITE = PermissionCode(value="teaching.update_lesson")
TENANT = "school-a"


def _seed_role_stack():
    """Alice: ACTIVE, sole membership teacher @ school-a (READ + WRITE)."""
    user, service = _seed_principal(
        email="alice@example.com",
        password="secret123",
        role_name="teacher",
        tenant=TENANT,
        codes=(READ, WRITE),
    )
    return user, service


def _seed_global_admin_stack():
    """System user holding ONLY a global super_admin role."""
    user, service = _seed_principal(
        email="sysadmin@example.com",
        password="password",
        role_name="super_admin",
        tenant=None,
        codes=(READ,),
        is_system_role=True,
    )
    return user, service


def _seed_principal(
    *,
    email: str,
    password: str,
    role_name: str,
    tenant: str | None,
    codes,
    is_system_role: bool = False,
):
    now = datetime.now(timezone.utc)
    audit = AuditInfo(created_at=now)
    user_repo = make_user_repo()
    session_repo = make_session_repo()
    assignment_repo = make_role_assignment_repo()
    role_repo = make_role_repo()

    user = User.create(
        email=Email(value=email),
        password_hash=make_hasher().hash(password),
        audit_info=audit,
    )
    user.activate(now)
    user_repo.add(user)

    role = Role.create(
        name=role_name,
        tenant_id=tenant,
        is_system=is_system_role,
        audit_info=audit,
    )
    for code in codes:
        role.add_permission(code)
    role_repo.add(role)

    assignment_repo.add(
        RoleAssignment.create(
            user_id=user.id,
            role_id=role.id,
            tenant_id=tenant,
            audit_info=audit,
        )
    )
    service = make_service(user_repo, session_repo, assignment_repo, role_repo)
    return user, service


def _decode(token: str):
    return make_token_validator(make_config()).validate(token)


class TestLoginSnapshot:
    def test_login_issues_default_tenant_and_snapshot_claims(self):
        user, service = _seed_role_stack()
        result = service.login(LoginRequest(email="alice@example.com", password="secret123"))

        assert result.tenant_id == TENANT
        assert result.permissions == [str(READ), str(WRITE)]
        assert result.snapshot_version
        assert result.roles  # response roles stay role ids (API parity)

        claims = _decode(result.access_token)
        assert claims is not None
        assert claims.tenant_id == TENANT
        assert set(claims.permissions) == {str(READ), str(WRITE)}
        assert claims.roles == ["teacher"]  # role NAMES in the snapshot
        assert claims.snapshot_version == result.snapshot_version

    def test_login_without_roles_keeps_tenant_none(self):
        user_repo = make_user_repo()
        session_repo = make_session_repo()
        seed_user_with_password(user_repo, "orphan@example.com")
        service = make_service(
            user_repo, session_repo, make_role_assignment_repo(), make_role_repo()
        )

        result = service.login(
            LoginRequest(
                email="orphan@example.com", password="correct horse battery staple"
            )
        )

        assert result.tenant_id is None
        assert result.permissions == []
        claims = _decode(result.access_token)
        assert claims is not None
        assert claims.tenant_id is None
        assert claims.permissions == []

    def test_login_global_role_has_no_default_tenant(self):
        user, service = _seed_global_admin_stack()
        result = service.login(LoginRequest(email="sysadmin@example.com", password="password"))

        assert result.tenant_id is None
        claims = _decode(result.access_token)
        assert claims is not None
        assert claims.tenant_id is None
        assert claims.roles == ["super_admin"]
        assert claims.permissions == [str(READ)]

    def test_response_roles_are_role_ids_for_api_parity(self):
        user, service = _seed_role_stack()
        result = service.login(LoginRequest(email="alice@example.com", password="secret123"))

        # Response roles = role ids (unchanged contract); claims = names.
        assert result.roles and result.roles[0] != "teacher"
        claims = _decode(result.access_token)
        assert claims is not None
        assert claims.roles == ["teacher"]

    def test_existing_service_without_repos_behaves_as_before(self):
        """No snapshot stack wired -> legacy behavior (empty roles/perms)."""
        user_repo = make_user_repo()
        session_repo = make_session_repo()
        seed_user_with_password(user_repo)
        service = make_service(user_repo, session_repo)

        result = service.login(
            LoginRequest(email="test@example.com", password="correct horse battery staple")
        )

        assert result.tenant_id is None
        assert result.permissions == []
        assert result.snapshot_version is None


class TestRefreshSnapshot:
    def test_refresh_carries_the_same_tenant_snapshot(self):
        user, service = _seed_role_stack()
        result = service.login(LoginRequest(email="alice@example.com", password="secret123"))

        refreshed = service.refresh(result.refresh_token)

        assert refreshed.tenant_id == TENANT
        claims = _decode(refreshed.access_token)
        assert claims is not None
        assert claims.tenant_id == TENANT
        assert set(claims.permissions) == {str(READ), str(WRITE)}
        assert claims.roles == ["teacher"]
        assert claims.snapshot_version == refreshed.snapshot_version

    def test_refresh_without_membership_falls_back_to_default_tenant(self):
        user, service = _seed_role_stack()
        result = service.login(LoginRequest(email="alice@example.com", password="secret123"))

        # Revoke the only membership -> the carried tenant is no longer valid;
        # refresh falls back to the default tenant resolution (none).
        assignments = service._role_assignment_repository.list_active_by_user(user.id)
        service._role_assignment_repository.remove(assignments[0])

        refreshed = service.refresh(result.refresh_token)
        assert refreshed.tenant_id is None
        claims = _decode(refreshed.access_token)
        assert claims is not None
        assert claims.tenant_id is None