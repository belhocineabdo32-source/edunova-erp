from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.application.identity.authorization_commands import SwitchTenantCommand
from app.application.identity.authorization_handlers import (
    CheckPermissionHandler,
    GetUserPermissionsHandler,
    ListUserTenantsHandler,
    SwitchTenantHandler,
)
from app.application.identity.authorization_queries import (
    CheckPermissionQuery,
    GetUserPermissionsQuery,
    ListUserTenantsQuery,
)
from app.application.identity.services.token_service import (
    ITokenIssuer,
    JwtConfig,
    TokenPayload,
)
from app.domains.identity.authorization import (
    SUPER_ADMIN_ROLE_NAME,
    EffectivePermissionProvider,
    RoleResolver,
)
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
    IRoleRepository,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.identifier import RoleId, UserId

READ = PermissionCode(value="teaching.record_attendance")
WRITE = PermissionCode(value="teaching.update_lesson")
PAY = PermissionCode(value="finance.pay_invoice")

FIXED_NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
AUDIT = AuditInfo(created_at=FIXED_NOW)

USER_ID = UserId("u-1")
SCHOOL_A = "school-a"
SCHOOL_B = "school-b"


# --- In-memory repositories (implement the Identity ABCs only) ---


class InMemoryRoleRepository(IRoleRepository):
    def __init__(self) -> None:
        self._store: dict[RoleId, Role] = {}
        self._seq = 0

    def next_id(self) -> RoleId:
        self._seq += 1
        return RoleId(f"role-{self._seq}")

    def add(self, role: Role) -> None:
        self._store[role.id] = role

    def update(self, role: Role) -> None:
        self._store[role.id] = role

    def remove(self, role: Role) -> None:
        self._store.pop(role.id, None)

    def get(self, role_id: str) -> Role | None:
        return self._store.get(RoleId(role_id))

    def get_by_id(self, role_id: RoleId) -> Role | None:
        return self._store.get(role_id)

    def exists_by_id(self, id: RoleId) -> bool:
        return id in self._store

    def get_by_name(self, name: str) -> Role | None:
        for role in self._store.values():
            if role.name == name:
                return role
        return None

    def exists_by_name(self, name: str) -> bool:
        return self.get_by_name(name) is not None

    def list_all(self) -> list[Role]:
        return list(self._store.values())

    def list_by_permission(self, code: PermissionCode) -> list[Role]:
        return [role for role in self._store.values() if role.has_permission(code)]

    def list_by_ids(self, role_ids: list[RoleId]) -> list[Role]:
        return [self._store[rid] for rid in role_ids if rid in self._store]

    def exists(self, **filters: object) -> bool:
        for role in self._store.values():
            if all(getattr(role, key, None) == value for key, value in filters.items()):
                return True
        return False


class InMemoryRoleAssignmentRepository(IRoleAssignmentRepository):
    def __init__(self) -> None:
        self._store: dict = {}
        self._seq = 0

    def next_id(self) -> object:
        self._seq += 1
        return self._seq

    def add(self, assignment: RoleAssignment) -> None:
        self._store[assignment.id] = assignment

    def update(self, assignment: RoleAssignment) -> None:
        self._store[assignment.id] = assignment

    def remove(self, assignment: RoleAssignment) -> None:
        self._store.pop(assignment.id, None)

    def get(self, assignment_id: str) -> RoleAssignment | None:
        for assignment in self._store.values():
            if str(assignment.id) == assignment_id:
                return assignment
        return None

    def get_by_id(self, assignment_id: object) -> RoleAssignment | None:
        return self._store.get(assignment_id)

    def exists_by_id(self, id: object) -> bool:
        return id in self._store

    def list_by_user(self, user_id: UserId) -> list[RoleAssignment]:
        return [a for a in self._store.values() if a.user_id == user_id]

    def list_active_by_user(self, user_id: UserId) -> list[RoleAssignment]:
        return [
            a for a in self.list_by_user(user_id) if a.is_active_at(FIXED_NOW)
        ]

    def list_active_by_user_and_tenant(
        self, user_id: UserId, tenant_id: str
    ) -> list[RoleAssignment]:
        return [
            a
            for a in self.list_active_by_user(user_id)
            if a.tenant_id is None or a.tenant_id == tenant_id
        ]

    def exists_active_by_user_and_role(self, user_id: UserId, role_id: RoleId) -> bool:
        return any(
            a.user_id == user_id
            and a.role_id == role_id
            and a.is_active_at(FIXED_NOW)
            for a in self._store.values()
        )

    def exists(self, **filters: object) -> bool:
        for assignment in self._store.values():
            if all(
                getattr(assignment, key, None) == value
                for key, value in filters.items()
            ):
                return True
        return False


# --- Fakes for the provider / role resolver ABCs ---


class FakePermissionProvider(EffectivePermissionProvider):
    def __init__(
        self, permissions: dict[tuple[str, str], frozenset[PermissionCode]]
    ) -> None:
        self._permissions = permissions

    def effective_permissions(
        self, user_id: UserId, tenant_id: str | None
    ) -> frozenset[PermissionCode]:
        return self._permissions.get((str(user_id), tenant_id), frozenset())

    def has_permission(
        self, user_id: UserId, code: PermissionCode, tenant_id: str | None
    ) -> bool:
        return code in self.effective_permissions(user_id, tenant_id)


class FakeRoleResolver(RoleResolver):
    def __init__(self, names: frozenset[str]) -> None:
        self._names = names

    def resolve_role_ids(
        self, user_id: UserId, tenant_id: str | None
    ) -> frozenset[RoleId]:
        return frozenset()

    def resolve_role_names(
        self, user_id: UserId, tenant_id: str | None
    ) -> frozenset[str]:
        return self._names


class FakeTokenIssuer(ITokenIssuer):
    def __init__(self) -> None:
        self.last_payload: TokenPayload | None = None

    def issue_access_token(self, payload: TokenPayload) -> str:
        self.last_payload = payload
        return f"jwt.{payload.tenant_id}.{payload.sub}"

    def issue_refresh_token(self, payload: TokenPayload, jti: str | None = None) -> str:
        return f"refresh.{jti or payload.jti}"


CONFIG = JwtConfig(secret_key="test-secret", access_token_ttl_minutes=30)


# --- Fixtures ---


@pytest.fixture
def seeded_repos():
    """One user with a tenant role (teacher @ school-a) and a global super-admin role."""
    role_repo = InMemoryRoleRepository()
    assign_repo = InMemoryRoleAssignmentRepository()

    teacher = Role.create(name="teacher", tenant_id=SCHOOL_A, audit_info=AUDIT)
    teacher.add_permission(READ)
    role_repo.add(teacher)

    super_admin = Role.create(
        name=SUPER_ADMIN_ROLE_NAME,
        tenant_id=None,
        is_system=True,
        audit_info=AUDIT,
    )
    super_admin.add_permission(PAY)
    role_repo.add(super_admin)

    assign_repo.add(
        RoleAssignment.create(
            user_id=USER_ID, role_id=teacher.id, tenant_id=SCHOOL_A, audit_info=AUDIT
        )
    )
    assign_repo.add(
        RoleAssignment.create(
            user_id=USER_ID, role_id=super_admin.id, tenant_id=None, audit_info=AUDIT
        )
    )
    return role_repo, assign_repo


def effective_provider() -> FakePermissionProvider:
    """Teacher @ school-a + global super-admin role => READ + PAY in school-a."""
    return FakePermissionProvider(
        {(str(USER_ID), SCHOOL_A): frozenset({READ, PAY})}
    )


class TestGetUserPermissionsHandler:
    def test_resolves_permissions_for_user_and_tenant(self):
        handler = GetUserPermissionsHandler(effective_provider())
        result = handler.handle(
            GetUserPermissionsQuery(user_id=str(USER_ID), tenant_id=SCHOOL_A)
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.user_id == str(USER_ID)
        assert dto.tenant_id == SCHOOL_A
        assert dto.permissions == sorted([str(READ), str(PAY)])

    def test_rejects_invalid_user_id(self):
        handler = GetUserPermissionsHandler(effective_provider())
        result = handler.handle(GetUserPermissionsQuery(user_id="", tenant_id=None))
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"


class TestCheckPermissionHandler:
    def test_allows_when_permission_in_scope(self):
        handler = CheckPermissionHandler(effective_provider(), FakeRoleResolver(frozenset()))
        result = handler.handle(
            CheckPermissionQuery(
                user_id=str(USER_ID),
                permission_code=str(READ),
                tenant_id=SCHOOL_A,
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.allowed is True
        assert dto.code == str(READ)

    def test_denies_when_permission_missing(self):
        handler = CheckPermissionHandler(effective_provider(), FakeRoleResolver(frozenset()))
        result = handler.handle(
            CheckPermissionQuery(
                user_id=str(USER_ID),
                permission_code=str(WRITE),
                tenant_id=SCHOOL_A,
            )
        )
        assert result.is_success
        assert result.unwrap().allowed is False

    def test_denies_resource_owned_by_other_tenant(self):
        handler = CheckPermissionHandler(effective_provider(), FakeRoleResolver(frozenset()))
        result = handler.handle(
            CheckPermissionQuery(
                user_id=str(USER_ID),
                permission_code=str(READ),
                tenant_id=SCHOOL_A,
                resource_owner_tenant_id=SCHOOL_B,
            )
        )
        assert result.unwrap().allowed is False
        assert result.unwrap().reason is not None

    def test_allows_cross_tenant_resource_for_super_admin(self):
        resolver = FakeRoleResolver(frozenset({SUPER_ADMIN_ROLE_NAME}))
        handler = CheckPermissionHandler(effective_provider(), resolver)
        result = handler.handle(
            CheckPermissionQuery(
                user_id=str(USER_ID),
                permission_code=str(READ),
                tenant_id=SCHOOL_A,
                resource_owner_tenant_id=SCHOOL_B,
            )
        )
        assert result.unwrap().allowed is True

    def test_rejects_invalid_permission_code(self):
        handler = CheckPermissionHandler(effective_provider(), FakeRoleResolver(frozenset()))
        result = handler.handle(
            CheckPermissionQuery(
                user_id=str(USER_ID), permission_code="not-a-code", tenant_id=SCHOOL_A
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"


class TestListUserTenantsHandler:
    def test_lists_tenant_memberships_with_roles(self, seeded_repos):
        role_repo, assign_repo = seeded_repos
        handler = ListUserTenantsHandler(assign_repo, role_repo)
        result = handler.handle(ListUserTenantsQuery(user_id=str(USER_ID)))
        assert result.is_success
        memberships = result.unwrap()
        assert len(memberships) == 1
        membership = memberships[0]
        assert membership.tenant_id == SCHOOL_A
        assert membership.role_names == ["teacher"]

    def test_excludes_global_system_memberships_from_tenants(self, seeded_repos):
        role_repo, assign_repo = seeded_repos
        handler = ListUserTenantsHandler(assign_repo, role_repo)
        memberships = handler.handle(
            ListUserTenantsQuery(user_id=str(USER_ID))
        ).unwrap()
        # Only school-a appears; the global super_admin assignment is not a tenant.
        assert [m.tenant_id for m in memberships] == [SCHOOL_A]

    def test_empty_when_no_assignments(self):
        handler = ListUserTenantsHandler(
            InMemoryRoleAssignmentRepository(), InMemoryRoleRepository()
        )
        result = handler.handle(ListUserTenantsQuery(user_id=str(USER_ID)))
        assert result.unwrap() == []


class TestSwitchTenantHandler:
    def test_switches_when_member(self, seeded_repos):
        role_repo, assign_repo = seeded_repos
        issuer = FakeTokenIssuer()
        handler = SwitchTenantHandler(
            assignment_repository=assign_repo,
            provider=effective_provider(),
            role_resolver=FakeRoleResolver(frozenset({"teacher"})),
            token_issuer=issuer,
            config=CONFIG,
        )
        result = handler.handle(
            SwitchTenantCommand(user_id=str(USER_ID), tenant_id=SCHOOL_A, sid="session-1")
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.tenant_id == SCHOOL_A
        assert dto.access_token.startswith("jwt.school-a.")
        assert dto.permissions == sorted([str(READ), str(PAY)])
        assert issuer.last_payload is not None
        assert issuer.last_payload.tenant_id == SCHOOL_A
        assert issuer.last_payload.sid == "session-1"
        assert issuer.last_payload.sub == str(USER_ID)

    def test_rejects_non_member(self):
        # A user with ONLY a tenant-scoped role cannot switch to another tenant.
        role_repo = InMemoryRoleRepository()
        assign_repo = InMemoryRoleAssignmentRepository()
        teacher = Role.create(name="teacher", tenant_id=SCHOOL_A, audit_info=AUDIT)
        role_repo.add(teacher)
        assign_repo.add(
            RoleAssignment.create(
                user_id=USER_ID, role_id=teacher.id, tenant_id=SCHOOL_A, audit_info=AUDIT
            )
        )
        handler = SwitchTenantHandler(
            assignment_repository=assign_repo,
            provider=FakePermissionProvider(
                {(str(USER_ID), SCHOOL_A): frozenset({READ})}
            ),
            role_resolver=FakeRoleResolver(frozenset({"teacher"})),
            token_issuer=FakeTokenIssuer(),
            config=CONFIG,
        )
        result = handler.handle(
            SwitchTenantCommand(user_id=str(USER_ID), tenant_id=SCHOOL_B)
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_MEMBER"

    def test_global_super_admin_membership_spans_tenants(self, seeded_repos):
        """ADR-027 §4: a global assignment admits the user to any tenant."""
        role_repo, assign_repo = seeded_repos
        handler = SwitchTenantHandler(
            assignment_repository=assign_repo,
            provider=effective_provider(),
            role_resolver=FakeRoleResolver(frozenset({SUPER_ADMIN_ROLE_NAME})),
            token_issuer=FakeTokenIssuer(),
            config=CONFIG,
        )
        result = handler.handle(
            SwitchTenantCommand(user_id=str(USER_ID), tenant_id=SCHOOL_B)
        )
        assert result.is_success
        assert result.unwrap().tenant_id == SCHOOL_B

    def test_rejects_empty_tenant_id(self, seeded_repos):
        role_repo, assign_repo = seeded_repos
        handler = SwitchTenantHandler(
            assignment_repository=assign_repo,
            provider=effective_provider(),
            role_resolver=FakeRoleResolver(frozenset()),
            token_issuer=FakeTokenIssuer(),
            config=CONFIG,
        )
        result = handler.handle(
            SwitchTenantCommand(user_id=str(USER_ID), tenant_id="")
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"
