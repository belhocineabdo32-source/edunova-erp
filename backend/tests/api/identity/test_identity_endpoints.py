from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.infrastructure.persistence.identity.tables import metadata
from app.main import app


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    """Create a file-based SQLite engine for testing.

    A temp file (not in-memory) avoids SQLite cross-thread / shared-cache
    locking issues with TestClient.
    """
    db_path = tmp_path_factory.mktemp("db") / "test_identity.db"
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
    # Clean up temp file
    if db_path.exists():
        db_path.unlink()


@pytest.fixture(autouse=True)
def _clean_tables(test_engine):
    """Truncate all tables before each test so rows don't leak between tests."""
    from sqlalchemy import text

    with test_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in metadata.sorted_tables:
            conn.execute(table.delete())
        conn.execute(text("PRAGMA foreign_keys=ON"))
        conn.commit()
    yield


@pytest.fixture
def client(test_engine):
    """Create a test client with database dependency override.

    Only ``get_db`` is overridden — every repository / UoW dependency resolves
    its ``Session`` through it, so each request gets exactly one session that is
    closed when the request completes. No orphaned sessions, no locking.
    """

    def override_get_db():
        session = Session(test_engine)
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    # Clean up overrides
    app.dependency_overrides.clear()


@pytest.fixture
def seed_user(test_engine):
    """Create a test user with password."""
    from datetime import datetime, timezone

    from sqlalchemy.orm import Session

    from app.domains.identity.entities.user import User
    from app.domains.identity.value_objects.email import Email
    from app.domains.shared.audit_info import AuditInfo
    from app.infrastructure.identity import Argon2Hasher

    hasher = Argon2Hasher()
    now = datetime.now(timezone.utc)
    user = User.create(
        email=Email(value="test@example.com"),
        password_hash=hasher.hash("correct horse battery staple"),
        audit_info=AuditInfo(created_at=now),
    )
    user.activate(now)

    from app.infrastructure.persistence.identity.user_repository import (
        SqlAlchemyUserRepository,
    )
    session = Session(test_engine)
    repo = SqlAlchemyUserRepository(session)
    repo.add(user)
    session.flush()
    session.commit()

    return user


def _super_admin_token(client, test_engine) -> str:
    """Provision a super admin (global super_admin role) and return its token.

    Used by role-management tests (ID-008A F5): role create/delete/assign/
    revoke are gated to super admins.
    """
    from datetime import datetime, timezone

    from sqlalchemy.orm import Session

    from app.domains.identity.entities.role import Role
    from app.domains.identity.entities.role_assignment import RoleAssignment
    from app.domains.identity.entities.user import User
    from app.domains.identity.value_objects.email import Email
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
    try:
        now = datetime.now(timezone.utc)
        hasher = Argon2Hasher()
        user_repo = SqlAlchemyUserRepository(session)
        user = User.create(
            email=Email(value="sysadmin@example.com"),
            password_hash=hasher.hash("sysadminpass1"),
            audit_info=AuditInfo(created_at=now),
        )
        user.activate(now)
        user_repo.add(user)
        session.flush()

        role_repo = SqlAlchemyRoleRepository(session)
        role = role_repo.get_by_name("super_admin")
        if role is None:
            role = Role.create(
                name="super_admin",
                is_system=True,
                audit_info=AuditInfo(created_at=now),
            )
            role_repo.add(role)
            session.flush()

        assignment_repo = SqlAlchemyRoleAssignmentRepository(session)
        assignment = RoleAssignment.create(
            user_id=user.id,
            role_id=role.id,
            tenant_id=None,  # global system role (ADR-027 §5)
            audit_info=AuditInfo(created_at=now),
        )
        assignment_repo.add(assignment)
        session.commit()
    finally:
        session.close()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "sysadmin@example.com", "password": "sysadminpass1"},
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


class TestAuthEndpoints:
    """Authentication endpoint tests."""

    def test_login_success(self, client, seed_user):
        """POST /api/v1/auth/login - valid credentials."""
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0
        assert data["user_id"] == str(seed_user.id)
        assert data["email"] == "test@example.com"
        assert "roles" in data
        assert "permissions" in data

    def test_login_invalid_password(self, client, seed_user):
        """POST /api/v1/auth/login - wrong password."""
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "wrongpassword"},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["code"] == "UNAUTHORIZED"

    def test_login_unknown_user(self, client):
        """POST /api/v1/auth/login - unknown email."""
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "unknown@example.com", "password": "anypassword"},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["code"] == "UNAUTHORIZED"

    def test_login_missing_fields(self, client):
        """POST /api/v1/auth/login - validation error."""
        response = client.post("/api/v1/auth/login", json={})
        assert response.status_code == 422

    def test_refresh_success(self, client, seed_user):
        """POST /api/v1/auth/refresh - valid refresh token."""
        # First login to get tokens
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        assert login_resp.status_code == 200
        refresh_token = login_resp.json()["refresh_token"]

        # Now refresh
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["refresh_token"] != refresh_token  # Token rotated
        assert data["user_id"] == str(seed_user.id)

    def test_refresh_invalid_token(self, client):
        """POST /api/v1/auth/refresh - invalid token."""
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid.token.here"},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["code"] == "UNAUTHORIZED"

    def test_refresh_missing_field(self, client):
        """POST /api/v1/auth/refresh - validation error."""
        response = client.post("/api/v1/auth/refresh", json={})
        assert response.status_code == 422

    def test_logout_success(self, client, seed_user):
        """POST /api/v1/auth/logout - valid access token."""
        # First login
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        assert login_resp.status_code == 200
        access_token = login_resp.json()["access_token"]

        # Now logout
        response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_logout_invalid_token(self, client):
        """POST /api/v1/auth/logout - invalid token."""
        response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert response.status_code == 401

    def test_logout_missing_auth(self, client):
        """POST /api/v1/auth/logout - no Authorization header."""
        response = client.post("/api/v1/auth/logout")
        assert response.status_code == 401


class TestUserEndpoints:
    """User endpoint tests."""

    def test_get_user_by_id(self, client, seed_user):
        """GET /api/v1/users/{id}."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            f"/api/v1/users/{seed_user.id}",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(seed_user.id)
        assert data["email"] == "test@example.com"
        assert data["status"] == "ACTIVE"

    def test_get_user_by_id_not_found(self, client, seed_user):
        """GET /api/v1/users/{id} - not found."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            "/api/v1/users/00000000-0000-0000-0000-000000000000",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 404
        data = response.json()
        assert data["code"] == "NOT_FOUND"

    def test_get_user_by_email(self, client, seed_user, test_engine):
        """GET /api/v1/users/by-email/{email} — super_admin only (email
        lookup is identity administration; ordinary users use /users/me)."""
        token = _super_admin_token(client, test_engine)

        response = client.get(
            "/api/v1/users/by-email/test@example.com",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"

    def test_get_user_unauthorized(self, client):
        """GET /api/v1/users/{id} - no auth."""
        response = client.get("/api/v1/users/test-id")
        assert response.status_code == 401

    def test_user_roles_endpoint(self, client, seed_user):
        """GET /api/v1/users/{id}/roles."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            f"/api/v1/users/{seed_user.id}/roles",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "assignments" in data or "roles" in data

    def test_user_sessions_endpoint(self, client, seed_user):
        """GET /api/v1/users/{id}/sessions."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            f"/api/v1/users/{seed_user.id}/sessions",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data


class TestRoleEndpoints:
    """Role endpoint tests."""

    def test_list_roles(self, client, seed_user):
        """GET /api/v1/roles."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            "/api/v1/roles",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "roles" in data

    def test_get_role_not_found(self, client, seed_user):
        """GET /api/v1/roles/{id} - not found."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            "/api/v1/roles/00000000-0000-0000-0000-000000000000",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 404

    def test_create_role(self, client, seed_user, test_engine):
        """POST /api/v1/roles (super admin only)."""
        access_token = _super_admin_token(client, test_engine)

        response = client.post(
            "/api/v1/roles",
            json={"name": "test_role", "description": "Test role"},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 201, response.text
        assert response.json()["name"] == "test_role"


class TestSessionEndpoints:
    """Session endpoint tests."""

    def test_list_user_sessions(self, client, seed_user):
        """GET /api/v1/sessions/user/{id}."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            f"/api/v1/sessions/user/{seed_user.id}",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data

    def test_list_user_active_sessions(self, client, seed_user):
        """GET /api/v1/sessions/user/{id}/active."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            f"/api/v1/sessions/user/{seed_user.id}/active",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data

    def test_get_session_not_found(self, client, seed_user):
        """GET /api/v1/sessions/{id} - not found."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            "/api/v1/sessions/00000000-0000-0000-0000-000000000000",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 404


class TestOpenAPISchema:
    """OpenAPI schema generation tests."""

    def test_openapi_generated(self, client):
        """GET /openapi.json should return valid schema."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert "openapi" in schema
        assert "paths" in schema
        # Check identity endpoints are in schema
        paths = schema["paths"]
        assert "/api/v1/auth/login" in paths
        assert "/api/v1/auth/refresh" in paths
        assert "/api/v1/auth/logout" in paths
        assert "/api/v1/users/{user_id}" in paths
        assert "/api/v1/roles" in paths
        assert "/api/v1/sessions/user/{user_id}" in paths

    def test_docs_accessible(self, client):
        """GET /docs should serve Swagger UI."""
        response = client.get("/docs")
        assert response.status_code == 200
        assert "swagger" in response.text.lower() or "openapi" in response.text.lower()


class TestErrorResponses:
    """Error response format tests."""

    def test_validation_error_format(self, client):
        """422 errors have correct format."""
        response = client.post("/api/v1/auth/login", json={"email": "invalid-email"})
        assert response.status_code == 422
        data = response.json()
        assert data["code"] == "VALIDATION_ERROR"
        assert "message" in data
        assert "details" in data

    def test_not_found_format(self, client, seed_user):
        """404 errors have correct format."""
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        access_token = login_resp.json()["access_token"]

        response = client.get(
            "/api/v1/users/00000000-0000-0000-0000-000000000000",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert response.status_code == 404
        data = response.json()
        assert data["code"] == "NOT_FOUND"
        assert "message" in data

    def test_unauthorized_format(self, client):
        """401 errors have correct format."""
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid"},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["code"] == "UNAUTHORIZED"
        assert "message" in data
class TestIdentityProvisioning:
    """ID-008 Phase 2/4: Identity owns provisioning; role lifecycle works."""

    @staticmethod
    def _login(client):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        assert resp.status_code == 200
        return resp.json()["access_token"]

    @staticmethod
    def _auth(token):
        return {"Authorization": f"Bearer {token}"}

    def test_create_user_provisions_pending_identity(self, client, seed_user, test_engine):
        """POST /api/v1/users (super_admin) -> PENDING, login gate closed
        until activation."""
        token = _super_admin_token(client, test_engine)
        response = client.post(
            "/api/v1/users",
            json={"email": "provision@example.com", "password": "provisionpass1"},
            headers=self._auth(token),
        )
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "PENDING"

        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "provision@example.com", "password": "provisionpass1"},
        )
        assert login_resp.status_code == 401

    def test_activate_user_enables_login(self, client, seed_user, test_engine):
        """POST /api/v1/users/{id}/activate (super_admin) -> ACTIVE and
        able to log in."""
        token = _super_admin_token(client, test_engine)
        created = client.post(
            "/api/v1/users",
            json={"email": "activate@example.com", "password": "activatepass1"},
            headers=self._auth(token),
        )
        assert created.status_code == 201
        user_id = created.json()["id"]

        activated = client.post(
            f"/api/v1/users/{user_id}/activate",
            headers=self._auth(token),
        )
        assert activated.status_code == 200
        assert activated.json()["status"] == "ACTIVE"

        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "activate@example.com", "password": "activatepass1"},
        )
        assert login_resp.status_code == 200

    def test_assign_and_revoke_role(self, client, seed_user, test_engine):
        """Role assignment creates tenant membership; revocation removes it.

        Role management is gated to super admins (ID-008A F5).
        """
        token = _super_admin_token(client, test_engine)

        created = client.post(
            "/api/v1/users",
            json={"email": "roleuser@example.com", "password": "roleuserpass1"},
            headers=self._auth(token),
        )
        user_id = created.json()["id"]
        client.post(f"/api/v1/users/{user_id}/activate", headers=self._auth(token))

        role_resp = client.post(
            "/api/v1/roles",
            json={"name": "provision_role", "description": "Created via API"},
            headers=self._auth(token),
        )
        assert role_resp.status_code == 201
        role_id = role_resp.json()["id"]

        assign_resp = client.post(
            "/api/v1/roles/assign",
            json={"user_id": user_id, "role_id": role_id, "tenant_id": "tenant-1"},
            headers=self._auth(token),
        )
        assert assign_resp.status_code == 201
        assignment = assign_resp.json()
        assert assignment["tenant_id"] == "tenant-1"
        assert assignment["is_active"] is True
        assignment_id = assignment["id"]

        revoke_resp = client.post(
            "/api/v1/roles/revoke",
            json={"assignment_id": assignment_id},
            headers=self._auth(token),
        )
        assert revoke_resp.status_code == 200
        assert revoke_resp.json()["revoked_at"] is not None


class TestIdentityAdminHardening:
    """Identity-plane administration boundaries (security hardening act).

    User provisioning/activation/email-lookup are super_admin-only (same
    boundary as role management, BR-AUTHZ-07); session data (incl.
    IP/user-agent) is owner-scoped — a user reads only their own sessions
    regardless of tenant membership.
    """

    @staticmethod
    def _ordinary_token(client):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        assert resp.status_code == 200
        return resp.json()["access_token"]

    @staticmethod
    def _auth(token):
        return {"Authorization": f"Bearer {token}"}

    @staticmethod
    def _provision_user(client, admin_token, email, password):
        created = client.post(
            "/api/v1/users",
            json={"email": email, "password": password},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert created.status_code == 201, created.text
        user_id = created.json()["id"]
        activated = client.post(
            f"/api/v1/users/{user_id}/activate",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert activated.status_code == 200, activated.text
        return user_id

    def test_ordinary_user_denied_user_provisioning(self, client, seed_user):
        """Ordinary authenticated user cannot POST /users (403)."""
        token = self._ordinary_token(client)
        response = client.post(
            "/api/v1/users",
            json={"email": "rogue@example.com", "password": "roguepass1"},
            headers=self._auth(token),
        )
        assert response.status_code == 403

    def test_ordinary_user_denied_user_activation(self, client, seed_user, test_engine):
        """Ordinary authenticated user cannot activate users (403)."""
        token = self._ordinary_token(client)
        admin_token = _super_admin_token(client, test_engine)
        user_id = self._provision_user(client, admin_token, "victim@example.com", "victimpass1")

        response = client.post(
            f"/api/v1/users/{user_id}/activate",
            headers=self._auth(token),
        )
        assert response.status_code == 403

    def test_ordinary_user_denied_email_lookup(self, client, seed_user):
        """Ordinary authenticated user cannot look users up by email (403) —
        no email enumeration."""
        token = self._ordinary_token(client)
        response = client.get(
            "/api/v1/users/by-email/test@example.com",
            headers=self._auth(token),
        )
        assert response.status_code == 403

    def test_ordinary_user_denied_other_users_sessions(self, client, seed_user, test_engine):
        """Ordinary user cannot enumerate another user's sessions (403) on
        any of the three session-read paths."""
        token = self._ordinary_token(client)
        admin_token = _super_admin_token(client, test_engine)
        other_id = self._provision_user(client, admin_token, "other@example.com", "otherpass1")

        assert client.get(
            f"/api/v1/sessions/user/{other_id}", headers=self._auth(token),
        ).status_code == 403
        assert client.get(
            f"/api/v1/sessions/user/{other_id}/active", headers=self._auth(token),
        ).status_code == 403
        assert client.get(
            f"/api/v1/users/{other_id}/sessions", headers=self._auth(token),
        ).status_code == 403

    def test_user_can_list_own_sessions(self, client, seed_user):
        """Self session listing remains fully functional (200)."""
        token = self._ordinary_token(client)
        assert client.get(
            f"/api/v1/sessions/user/{seed_user.id}", headers=self._auth(token),
        ).status_code == 200
        assert client.get(
            f"/api/v1/sessions/user/{seed_user.id}/active", headers=self._auth(token),
        ).status_code == 200
        assert client.get(
            f"/api/v1/users/{seed_user.id}/sessions", headers=self._auth(token),
        ).status_code == 200

    def test_super_admin_administration_remains_functional(self, client, seed_user, test_engine):
        """Super admin can provision, activate, look up by email, and read
        another user's sessions (legitimate operational behavior)."""
        admin_token = _super_admin_token(client, test_engine)
        headers = self._auth(admin_token)

        created = client.post(
            "/api/v1/users",
            json={"email": "adminflow@example.com", "password": "adminflowpass1"},
            headers=headers,
        )
        assert created.status_code == 201
        user_id = created.json()["id"]

        activated = client.post(f"/api/v1/users/{user_id}/activate", headers=headers)
        assert activated.status_code == 200
        assert activated.json()["status"] == "ACTIVE"

        by_email = client.get("/api/v1/users/by-email/adminflow@example.com", headers=headers)
        assert by_email.status_code == 200
        assert by_email.json()["id"] == user_id

        sessions = client.get(f"/api/v1/sessions/user/{user_id}", headers=headers)
        assert sessions.status_code == 200
        assert "sessions" in sessions.json()

    def test_same_tenant_membership_does_not_widen_session_access(
        self, client, seed_user, test_engine,
    ):
        """Two users holding the SAME tenant role still cannot read each
        other's sessions — session visibility is ownership-scoped, not
        tenant-scoped."""
        admin_token = _super_admin_token(client, test_engine)
        headers = self._auth(admin_token)
        other_id = self._provision_user(client, admin_token, "same-tenant@example.com", "sametenantpass1")

        role_resp = client.post(
            "/api/v1/roles",
            json={"name": "tenant_member_shared", "description": "shared tenant role"},
            headers=headers,
        )
        assert role_resp.status_code == 201
        role_id = role_resp.json()["id"]
        for uid in (str(seed_user.id), other_id):
            assigned = client.post(
                "/api/v1/roles/assign",
                json={"user_id": uid, "role_id": role_id, "tenant_id": "tenant-shared"},
                headers=headers,
            )
            assert assigned.status_code == 201

        token = self._ordinary_token(client)
        assert client.get(
            f"/api/v1/sessions/user/{other_id}", headers=self._auth(token),
        ).status_code == 403

    def test_cross_tenant_users_cannot_read_each_others_sessions(
        self, client, seed_user, test_engine,
    ):
        """A user whose target holds a role in a DIFFERENT tenant still gets
        403 — the identity plane is tenant-independent and ownership rules
        subsume tenant boundaries."""
        admin_token = _super_admin_token(client, test_engine)
        headers = self._auth(admin_token)
        foreign_id = self._provision_user(client, admin_token, "cross-tenant@example.com", "crosstenantpass1")

        role_resp = client.post(
            "/api/v1/roles",
            json={"name": "tenant_member_other", "description": "other tenant role"},
            headers=headers,
        )
        assert role_resp.status_code == 201
        assigned = client.post(
            "/api/v1/roles/assign",
            json={"user_id": foreign_id, "role_id": role_resp.json()["id"], "tenant_id": "tenant-other"},
            headers=headers,
        )
        assert assigned.status_code == 201

        token = self._ordinary_token(client)
        assert client.get(
            f"/api/v1/sessions/user/{foreign_id}", headers=self._auth(token),
        ).status_code == 403
        assert client.get(
            f"/api/v1/sessions/user/{foreign_id}/active", headers=self._auth(token),
        ).status_code == 403

    def test_existing_role_listing_behavior_unchanged(self, client, seed_user):
        """GET /api/v1/roles remains available to authenticated users
        (pre-existing behavior preserved)."""
        token = self._ordinary_token(client)
        assert client.get("/api/v1/roles", headers=self._auth(token)).status_code == 200


class TestRoleManagementSecurity:
    """ID-008A F5: role management must reject non-super-admins (403) and
    system-role assignment must be blocked at the handler level."""

    def _plain_token(self, client, seed_user):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        assert resp.status_code == 200
        return resp.json()["access_token"]

    def test_create_role_forbidden_for_plain_user(self, client, seed_user):
        token = self._plain_token(client, seed_user)
        response = client.post(
            "/api/v1/roles",
            json={"name": "escalated_role", "description": "x"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == "FORBIDDEN"

    def test_assign_role_forbidden_for_plain_user(self, client, seed_user):
        token = self._plain_token(client, seed_user)
        response = client.post(
            "/api/v1/roles/assign",
            json={
                "user_id": str(seed_user.id),
                "role_id": "00000000-0000-0000-0000-000000000001",
                "tenant_id": None,
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403

    def test_revoke_role_forbidden_for_plain_user(self, client, seed_user):
        token = self._plain_token(client, seed_user)
        response = client.post(
            "/api/v1/roles/revoke",
            json={"assignment_id": "00000000-0000-0000-0000-000000000001"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403

    def test_delete_role_forbidden_for_plain_user(self, client, seed_user):
        token = self._plain_token(client, seed_user)
        response = client.delete(
            "/api/v1/roles/00000000-0000-0000-0000-000000000001",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403

    def test_system_role_assignment_blocked_at_handler(
        self, client, seed_user, test_engine
    ):
        """Even a super admin cannot grant a system role through the API —
        system-role grants are bootstrap-script only (BR-ROLE-02)."""
        token = _super_admin_token(client, test_engine)
        from sqlalchemy.orm import Session

        from app.infrastructure.persistence.identity.role_repository import (
            SqlAlchemyRoleRepository,
        )

        session = Session(test_engine)
        try:
            role_repo = SqlAlchemyRoleRepository(session)
            role = role_repo.get_by_name("super_admin")
            assert role is not None
            role_id = str(role.id)
        finally:
            session.close()

        response = client.post(
            "/api/v1/roles/assign",
            json={
                "user_id": str(seed_user.id),
                "role_id": role_id,
                "tenant_id": None,
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 400
        assert response.json()["code"] == "SYSTEM_ROLE_PROTECTED"


class TestRolePermissionAdministration:
    """OWNER DECISION 2026-08-28 — ``admission.decide`` must stay an ordinary
    permission that is *grantable/revocable* for Receptionist or any other role
    "through the existing role/permission administration mechanism".

    Before this endpoint pair the platform could only set permissions at role
    *creation*: there was no way to grant or revoke a capability on a role that
    already existed, so "configurable for another role" was not actually true.
    These tests paper the mechanism itself; the authorization consequence (a
    role that holds the code can decide, one that does not gets 403) is papered
    against the admission endpoints.
    """

    def _plain_token(self, client, seed_user):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "correct horse battery staple"},
        )
        assert resp.status_code == 200
        return resp.json()["access_token"]

    def _make_role(self, client, token, name: str) -> str:
        created = client.post(
            "/api/v1/roles",
            json={"name": name, "description": "Reception desk"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert created.status_code == 201, created.text
        assert created.json()["permissions"] == []
        return created.json()["id"]

    def test_grant_admission_decide_to_a_receptionist_role(self, client, seed_user, test_engine):
        token = _super_admin_token(client, test_engine)
        role_id = self._make_role(client, token, "Receptionist")

        response = client.post(
            f"/api/v1/roles/{role_id}/permissions",
            json={"permission_code": "admission.decide"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200, response.text
        assert response.json()["permissions"] == ["admission.decide"]

        # Durable, not just echoed back.
        fetched = client.get(
            f"/api/v1/roles/{role_id}", headers={"Authorization": f"Bearer {token}"}
        )
        assert fetched.json()["permissions"] == ["admission.decide"]

    def test_revoke_admission_decide_again(self, client, seed_user, test_engine):
        token = _super_admin_token(client, test_engine)
        role_id = self._make_role(client, token, "Receptionist")
        client.post(
            f"/api/v1/roles/{role_id}/permissions",
            json={"permission_code": "admission.decide"},
            headers={"Authorization": f"Bearer {token}"},
        )

        response = client.delete(
            f"/api/v1/roles/{role_id}/permissions/admission.decide",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200, response.text
        assert response.json()["permissions"] == []

    def test_granting_twice_is_a_conflict(self, client, seed_user, test_engine):
        token = _super_admin_token(client, test_engine)
        role_id = self._make_role(client, token, "Receptionist")
        body = {"permission_code": "admission.decide"}
        headers = {"Authorization": f"Bearer {token}"}
        assert client.post(f"/api/v1/roles/{role_id}/permissions", json=body, headers=headers).status_code == 200

        response = client.post(f"/api/v1/roles/{role_id}/permissions", json=body, headers=headers)
        assert response.status_code == 409
        assert response.json()["code"] == "CONFLICT"

    def test_revoking_what_the_role_does_not_hold_is_404(self, client, seed_user, test_engine):
        token = _super_admin_token(client, test_engine)
        role_id = self._make_role(client, token, "Receptionist")

        response = client.delete(
            f"/api/v1/roles/{role_id}/permissions/admission.decide",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 404
        assert response.json()["code"] == "NOT_FOUND"

    def test_unknown_role_is_404(self, client, seed_user, test_engine):
        token = _super_admin_token(client, test_engine)
        response = client.post(
            "/api/v1/roles/00000000-0000-0000-0000-000000000000/permissions",
            json={"permission_code": "admission.decide"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 404
        assert response.json()["code"] == "NOT_FOUND"

    def test_malformed_permission_code_is_rejected(self, client, seed_user, test_engine):
        token = _super_admin_token(client, test_engine)
        role_id = self._make_role(client, token, "Receptionist")

        response = client.post(
            f"/api/v1/roles/{role_id}/permissions",
            json={"permission_code": "NotAPermission"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 400
        assert response.json()["code"] == "VALIDATION_ERROR"

    def test_system_role_permissions_cannot_be_changed(self, client, seed_user, test_engine):
        """The canonical seed owns system-role composition: a grant made here
        would be pruned on the seed's next run, so the write is refused rather
        than reported as durable."""
        token = _super_admin_token(client, test_engine)
        from sqlalchemy.orm import Session

        from app.infrastructure.persistence.identity.role_repository import (
            SqlAlchemyRoleRepository,
        )

        session = Session(test_engine)
        try:
            role = SqlAlchemyRoleRepository(session).get_by_name("super_admin")
            assert role is not None and role.is_system is True
            system_role_id = str(role.id)
        finally:
            session.close()

        response = client.post(
            f"/api/v1/roles/{system_role_id}/permissions",
            json={"permission_code": "admission.decide"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403
        assert response.json()["code"] == "FORBIDDEN"

    def test_grant_forbidden_for_plain_user(self, client, seed_user):
        """A hidden button is not a security control: the endpoint itself is
        gated, so a non-super-admin cannot self-grant ``admission.decide``."""
        token = self._plain_token(client, seed_user)
        response = client.post(
            "/api/v1/roles/00000000-0000-0000-0000-000000000001/permissions",
            json={"permission_code": "admission.decide"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403

    def test_revoke_forbidden_for_plain_user(self, client, seed_user):
        token = self._plain_token(client, seed_user)
        response = client.delete(
            "/api/v1/roles/00000000-0000-0000-0000-000000000001/permissions/admission.decide",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403

    def test_grant_requires_authentication(self, client, seed_user):
        response = client.post(
            "/api/v1/roles/00000000-0000-0000-0000-000000000001/permissions",
            json={"permission_code": "admission.decide"},
        )
        assert response.status_code == 401
