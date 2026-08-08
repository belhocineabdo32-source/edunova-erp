"""PermissionSnapshotService unit tests (TECH-003 P2).

Verifies the default-active-tenant resolution (ADR-027 §9.1), the snapshot
shape (tenant / roles / permissions / version), and version stability — all
against in-memory Identity repositories.
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.application.identity.services.permission_snapshot import (
    PermissionSnapshotService,
    snapshot_version,
)
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.user import User
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from app.infrastructure.identity.permission_provider import (
    RepositoryEffectivePermissionProvider,
)
from app.infrastructure.identity.role_resolver import RepositoryRoleResolver
from tests.infrastructure.identity.test_auth_service_fixtures import (
    make_role_assignment_repo,
    make_role_repo,
    make_user_repo,
)

READ = PermissionCode(value="teaching.record_attendance")
WRITE = PermissionCode(value="teaching.update_lesson")

TENANT_A = "school-a"
TENANT_B = "school-b"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _service_and_repos():
    """Build a snapshot service over fresh in-memory repos."""
    user_repo = make_user_repo()
    assignment_repo = make_role_assignment_repo()
    role_repo = make_role_repo()
    provider = RepositoryEffectivePermissionProvider(assignment_repo, role_repo)
    resolver = RepositoryRoleResolver(assignment_repo, role_repo)
    service = PermissionSnapshotService(assignment_repo, provider, resolver)
    return service, user_repo, assignment_repo, role_repo


def _seed_user(user_repo) -> User:
    now = _now()
    user = User.create(
        email=Email(value="snapshot@example.com"),
        password_hash="x",
        audit_info=AuditInfo(created_at=now),
    )
    user.activate(now)
    user_repo.add(user)
    return user


def _seed_role(role_repo, name: str, tenant_id: str | None, *codes) -> Role:
    role = Role.create(name=name, tenant_id=tenant_id, audit_info=AuditInfo(created_at=_now()))
    for code in codes:
        role.add_permission(code)
    role_repo.add(role)
    return role


def _assign(assignment_repo, user, role, tenant_id: str | None) -> None:
    assignment_repo.add(
        RoleAssignment.create(
            user_id=user.id,
            role_id=role.id,
            tenant_id=tenant_id,
            audit_info=AuditInfo(created_at=_now()),
        )
    )


class TestDefaultTenantResolution:
    """ADR-027 §9.1 — deterministic default active tenant at login."""

    def test_sole_membership_selects_that_tenant(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo, "teacher", TENANT_A, READ)
        _assign(assignment_repo, user, role, TENANT_A)

        assert service.default_tenant_id(user.id) == TENANT_A

    def test_multiple_memberships_select_lexicographically_first(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)
        role_a = _seed_role(role_repo, "teacher-a", TENANT_A, READ)
        role_b = _seed_role(role_repo, "teacher-b", TENANT_B, WRITE)
        _assign(assignment_repo, user, role_a, TENANT_A)
        _assign(assignment_repo, user, role_b, TENANT_B)

        # Deterministic: sorted(tenants)[0].
        assert service.default_tenant_id(user.id) == min(TENANT_A, TENANT_B)

    def test_global_roles_never_select_a_tenant(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo, "super_admin", None, READ)
        _assign(assignment_repo, user, role, None)

        assert service.default_tenant_id(user.id) is None

    def test_no_assignments_yields_none(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)

        assert service.default_tenant_id(user.id) is None


class TestSnapshotBuild:
    def test_snapshot_carries_tenant_roles_permissions(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo, "teacher", TENANT_A, READ, WRITE)
        _assign(assignment_repo, user, role, TENANT_A)

        snap = service.build(user.id, TENANT_A)

        assert snap.tenant_id == TENANT_A
        assert snap.role_ids == frozenset({str(role.id)})
        assert snap.role_names == frozenset({"teacher"})
        assert snap.permissions == frozenset({str(READ), str(WRITE)})
        assert snap.version

    def test_version_is_stable_for_identical_snapshot(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo, "teacher", TENANT_A, READ)
        _assign(assignment_repo, user, role, TENANT_A)

        first = service.build(user.id, TENANT_A)
        second = service.build(user.id, TENANT_A)

        assert first.version == second.version

    def test_version_flips_when_permissions_change(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo, "teacher", TENANT_A, READ)
        _assign(assignment_repo, user, role, TENANT_A)

        before = service.build(user.id, TENANT_A)
        role.add_permission(WRITE)
        role_repo.update(role)
        after = service.build(user.id, TENANT_A)

        assert before.version != after.version

    def test_version_flips_when_tenant_changes(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo, "teacher", TENANT_A, READ)
        _assign(assignment_repo, user, role, TENANT_A)

        tenant_a = service.build(user.id, TENANT_A)
        tenant_b = service.build(user.id, TENANT_B)

        assert tenant_a.version != tenant_b.version

    def test_snapshot_version_helper_is_content_addressed(self):
        v1 = snapshot_version("t1", frozenset({"a"}), frozenset({"x.y"}))
        v2 = snapshot_version("t1", frozenset({"a"}), frozenset({"x.y"}))
        v3 = snapshot_version("t1", frozenset({"a"}), frozenset({"x.z"}))

        assert v1 == v2
        assert v1 != v3
        assert len(v1) == 16


class TestMembershipProbe:
    def test_active_membership_true_for_tenant_member(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo, "teacher", TENANT_A, READ)
        _assign(assignment_repo, user, role, TENANT_A)

        assert service.has_active_membership(user.id, TENANT_A) is True
        assert service.has_active_membership(user.id, TENANT_B) is False

    def test_global_role_spans_all_tenants(self):
        service, user_repo, assignment_repo, role_repo = _make_user_and_repos()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo, "super_admin", None, READ)
        _assign(assignment_repo, user, role, None)

        assert service.has_active_membership(user.id, TENANT_A) is True


def _make_user_and_repos():
    """(service, user_repo, assignment_repo, role_repo) — fresh state."""
    return _make_service_helper()


def _make_service_helper():
    user_repo = make_user_repo()
    assignment_repo = make_role_assignment_repo()
    role_repo = make_role_repo()
    provider = RepositoryEffectivePermissionProvider(assignment_repo, role_repo)
    resolver = RepositoryRoleResolver(assignment_repo, role_repo)
    service = PermissionSnapshotService(assignment_repo, provider, resolver)
    return service, user_repo, assignment_repo, role_repo