from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
    require_role,
    require_tenant,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.infrastructure.persistence.identity.tables import metadata
from app.main import app

PASSWORD = "correct horse battery staple"
SCHOOL_A = "school-a"
SCHOOL_B = "school-b"
READ = "teaching.record_attendance"
WRITE = "teaching.update_lesson"


# --- Synthetic routes exercising the ID-007 authorization decorators ---

_decorator_router = APIRouter(prefix="/test/authorization", tags=["test"])


@_decorator_router.get("/permission")
async def _test_permission(
    _: ICurrentUser = Depends(require_permission(READ)),
) -> dict[str, bool]:
    return {"ok": True}


@_decorator_router.get("/any-permission")
async def _test_any_permission(
    _: ICurrentUser = Depends(require_permission(READ, WRITE)),
) -> dict[str, bool]:
    return {"ok": True}


@_decorator_router.get("/role")
async def _test_role(
    _: ICurrentUser = Depends(require_role("teacher")),
) -> dict[str, bool]:
    return {"ok": True}


@_decorator_router.get("/tenant")
async def _test_tenant(
    _: ICurrentUser = Depends(require_tenant(SCHOOL_A)),
) -> dict[str, bool]:
    return {"ok": True}


@_decorator_router.get("/current-tenant")
async def _test_current_tenant(
    tenant_id: str = Depends(get_current_tenant),
) -> dict[str, str]:
    return {"tenant_id": tenant_id}


app.include_router(_decorator_router)


# --- Fixtures (mirror tests/api/identity/test_identity_endpoints.py) ---


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Shadow the root Postgres autouse fixture.

    The authorization endpoint tests run against a file-backed SQLite engine
    (like tests/infrastructure/identity) rather than the live PostgreSQL test
    database, so the root fixture's create_database() must not run here.
    """
    yield


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_authz.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        echo=False,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    metadata.create_all(engine)
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture(autouse=True)
def _clean_tables(test_engine):
    with test_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in metadata.sorted_tables:
            conn.execute(table.delete())
        conn.execute(text("PRAGMA foreign_keys=ON"))
        conn.commit()
    yield


@pytest.fixture
def client(test_engine):
    def override_get_db():
        session = Session(test_engine)
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def seed_user(test_engine):
    """ACTIVE user holding teacher @ school-a with READ permission."""
    from app.domains.identity.entities.role import Role
    from app.domains.identity.entities.role_assignment import RoleAssignment
    from app.domains.identity.entities.user import User
    from app.domains.identity.value_objects.email import Email
    from app.domains.identity.value_objects.permission_code import PermissionCode
    from app.domains.shared.audit_info import AuditInfo
    from app.infrastructure.identity import Argon2Hasher
    from app.infrastructure.persistence.identity.role_assignment_repository import (
        SqlAlchemyRoleAssignmentRepository,
    )
    from app.infrastructure.persistence.identity.role_repository import (
        SqlAlchemyRoleRepository,
    )
    from app.infrastructure.persistence.identity.user_repository import (
        SqlAlchemyUserRepository,
    )

    session = Session(test_engine)
    now = datetime.now(timezone.utc)
    audit = AuditInfo(created_at=now)
    hasher = Argon2Hasher()

    user = User.create(
        email=Email(value="authz@example.com"),
        password_hash=hasher.hash(PASSWORD),
        audit_info=audit,
    )
    user.activate(now)

    teacher = Role.create(name="teacher", tenant_id=SCHOOL_A, audit_info=audit)
    teacher.add_permission(PermissionCode(value=READ))

    SqlAlchemyUserRepository(session).add(user)
    SqlAlchemyRoleRepository(session).add(teacher)
    SqlAlchemyRoleAssignmentRepository(session).add(
        RoleAssignment.create(
            user_id=user.id, role_id=teacher.id, tenant_id=SCHOOL_A, audit_info=audit
        )
    )
    session.commit()
    session.close()
    return user


@pytest.fixture
def seed_orphan_user(test_engine):
    """ACTIVE user with NO tenant/role membership.

    Used to exercise the no-active-tenant path: ADR-027 §9.1 selects the
    default tenant from memberships — a principal without any tenant-scoped
    assignment keeps ``tenant_id`` None at login.
    """
    from app.domains.identity.entities.user import User
    from app.domains.identity.value_objects.email import Email
    from app.domains.shared.audit_info import AuditInfo
    from app.infrastructure.identity import Argon2Hasher
    from app.infrastructure.persistence.identity.user_repository import (
        SqlAlchemyUserRepository,
    )

    session = Session(test_engine)
    now = datetime.now(timezone.utc)
    audit = AuditInfo(created_at=now)
    hasher = Argon2Hasher()

    user = User.create(
        email=Email(value="orphan@example.com"),
        password_hash=hasher.hash(PASSWORD),
        audit_info=audit,
    )
    user.activate(now)
    SqlAlchemyUserRepository(session).add(user)
    session.commit()
    session.close()
    return user


def login(client: TestClient, email: str = "authz@example.com") -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def switch(client: TestClient, token: str, tenant_id: str) -> str:
    response = client.post(
        "/api/v1/tenants/switch",
        json={"tenant_id": tenant_id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class TestAuthenticationRequired:
    def test_permissions_requires_auth(self, client):
        assert client.get("/api/v1/permissions").status_code == 401

    def test_permissions_check_requires_auth(self, client):
        response = client.post(
            "/api/v1/permissions/check", json={"code": READ}
        )
        assert response.status_code == 401

    def test_tenants_requires_auth(self, client):
        assert client.get("/api/v1/tenants").status_code == 401

    def test_switch_requires_auth(self, client):
        assert (
            client.post("/api/v1/tenants/switch", json={"tenant_id": SCHOOL_A})
            .status_code
            == 401
        )


class TestEffectivePermissionsEndpoint:
    def test_returns_permissions_for_active_tenant(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        response = client.get("/api/v1/permissions", headers=auth(token))
        assert response.status_code == 200
        data = response.json()
        assert data["tenant_id"] == SCHOOL_A
        assert data["permissions"] == [READ]

    def test_reports_invalid_permission_code_as_400(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        response = client.post(
            "/api/v1/permissions/check",
            json={"code": "not-a-valid-code"},
            headers=auth(token),
        )
        assert response.status_code == 400


class TestCheckPermissionEndpoint:
    def test_allows_held_permission(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        response = client.post(
            "/api/v1/permissions/check",
            json={"code": READ},
            headers=auth(token),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["allowed"] is True

    def test_denies_missing_permission(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        response = client.post(
            "/api/v1/permissions/check",
            json={"code": WRITE},
            headers=auth(token),
        )
        assert response.status_code == 200
        assert response.json()["allowed"] is False

    def test_denies_cross_tenant_resource(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        response = client.post(
            "/api/v1/permissions/check",
            json={"code": READ, "resource_owner_tenant_id": SCHOOL_B},
            headers=auth(token),
        )
        assert response.status_code == 200
        assert response.json()["allowed"] is False


class TestTenantEndpoints:
    def test_list_memberships(self, client, seed_user):
        token = login(client)
        response = client.get("/api/v1/tenants", headers=auth(token))
        assert response.status_code == 200
        tenants = response.json()["tenants"]
        assert [t["tenant_id"] for t in tenants] == [SCHOOL_A]
        assert tenants[0]["role_names"] == ["teacher"]

    def test_switch_success_returns_token_with_new_tenant(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        assert token.startswith("ey")  # JWT header base64
        # The switched token must carry the new tenant (round-trip through the API).
        me = client.get("/api/v1/permissions", headers=auth(token))
        assert me.json()["tenant_id"] == SCHOOL_A

    def test_switch_rejects_non_member(self, client, seed_user):
        token = login(client)
        response = client.post(
            "/api/v1/tenants/switch",
            json={"tenant_id": SCHOOL_B},
            headers=auth(token),
        )
        assert response.status_code == 403


class TestAuthorizationDecorators:
    def test_permission_decorator_allows_when_held(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        assert client.get("/test/authorization/permission", headers=auth(token)).status_code == 200

    def test_permission_decorator_denies_when_missing(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        # READ + WRITE are both required by /test/authorization/any-permission.
        response = client.get("/test/authorization/any-permission", headers=auth(token))
        assert response.status_code == 403
        assert response.json()["code"] == "FORBIDDEN"

    def test_permission_decorator_denies_anonymous(self, client):
        assert client.get("/test/authorization/permission").status_code == 401

    def test_role_decorator(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        assert client.get("/test/authorization/role", headers=auth(token)).status_code == 200

    def test_tenant_decorator_allows_when_active_tenant_matches(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        assert client.get("/test/authorization/tenant", headers=auth(token)).status_code == 200

    def test_tenant_decorator_denies_when_no_active_tenant(self, client, seed_user, seed_orphan_user):
        # No tenant-scoped membership -> tenant_id stays None even after the
        # login snapshot (ADR-027 §9.1) -> RequireTenant denies.
        token = login(client, "orphan@example.com")
        response = client.get("/test/authorization/tenant", headers=auth(token))
        assert response.status_code == 403

    def test_current_tenant_resolver_denies_without_active_tenant(self, client, seed_user, seed_orphan_user):
        token = login(client, "orphan@example.com")
        assert client.get("/test/authorization/current-tenant", headers=auth(token)).status_code == 403

    def test_fresh_token_carries_default_tenant_snapshot(self, client, seed_user):
        """TECH-003: fresh login resolves the default active tenant (ADR-027
        §9.1) from the sole membership — no switch required."""
        token = login(client)
        response = client.get(
            "/test/authorization/current-tenant", headers=auth(token)
        )
        assert response.status_code == 200
        assert response.json()["tenant_id"] == SCHOOL_A

    def test_fresh_login_token_has_permissions_without_switch(self, client, seed_user):
        """TECH-003: the login token carries the permission snapshot and the
        permission decorator evaluates from claims (zero Identity lookups)."""
        token = login(client)
        assert client.get(
            "/test/authorization/permission", headers=auth(token)
        ).status_code == 200

    def test_login_response_exposes_tenant_snapshot(self, client, seed_user):
        """TECH-003: login response exposes the active tenant + snapshot id."""
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "authz@example.com", "password": PASSWORD},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["tenant_id"] == SCHOOL_A
        assert data["permissions"] == [READ]
        assert data["roles"]
        assert data["snapshot_version"]

    def test_current_tenant_resolver_returns_active_tenant(self, client, seed_user):
        token = switch(client, login(client), SCHOOL_A)
        response = client.get("/test/authorization/current-tenant", headers=auth(token))
        assert response.status_code == 200
        assert response.json()["tenant_id"] == SCHOOL_A
