"""BCMP-002 (Enrollment BC) — enrollments API end-to-end tests.

Covers the ADR-028 §14 exit criteria exercised via HTTP: authorization
gates (enrollments.view/create/update), tenant isolation (403 cross-tenant,
scoped lists), ADR-029 §7.4 cancel-on-ACTIVE equivalence, the ratified
command surface (assign-group/pause/resume/promote/withdraw/fail), the
open-enrollment invariant (409), legacy parity (activate-without-group 422),
and optimistic concurrency (version in responses).
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

ENROLLMENT_PAYLOAD = {
    "student_id": "student-1",
    "subject_id": "subject-1",
    "program_id": "program-1",
    "level_id": "level-1",
    "level_code": "L1",
    "level_name": "Level One",
    "group_id": "group-1",
}


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_enrollments.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture(autouse=True)
def _clean_tables(test_engine):
    with test_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in Base.metadata.sorted_tables:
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


def _provision_user(
    engine,
    email: str,
    password: str,
    *,
    tenant_id: str | None = None,
    permission_codes: tuple[str, ...] = (),
) -> str:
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

    session = Session(engine)
    try:
        now = datetime.now(timezone.utc)
        user_repo = SqlAlchemyUserRepository(session)
        user = User.create(
            email=Email(value=email),
            password_hash=Argon2Hasher().hash(password),
            audit_info=AuditInfo(created_at=now),
        )
        user.activate(now)
        user_repo.add(user)
        session.flush()

        if tenant_id is not None:
            role_repo = SqlAlchemyRoleRepository(session)
            role = role_repo.get_by_name(f"role-{tenant_id}")
            if role is None:
                role = Role.create(
                    name=f"role-{tenant_id}",
                    audit_info=AuditInfo(created_at=now),
                )
                for code in permission_codes:
                    role.add_permission(PermissionCode(value=code))
                role_repo.add(role)
                session.flush()

            assignment_repo = SqlAlchemyRoleAssignmentRepository(session)
            assignment = RoleAssignment.create(
                user_id=user.id,
                role_id=role.id,
                tenant_id=tenant_id,
                audit_info=AuditInfo(created_at=now),
            )
            assignment_repo.add(assignment)
            session.flush()

        session.commit()
        return str(user.id)
    finally:
        session.close()


def _login(client, email: str, password: str) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _switch(client, token: str, tenant_id: str) -> str:
    resp = client.post(
        "/api/v1/tenants/switch",
        json={"tenant_id": tenant_id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


ADMIN_CODES = ("enrollments.view", "enrollments.create", "enrollments.update")


class TestEnrollmentsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/enrollments").status_code == 401
        assert client.post("/enrollments", json=ENROLLMENT_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _login(client, "viewer@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        assert client.get("/enrollments", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("enrollments.view",),
        )
        token = _login(client, "reader@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        resp = client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 403

    def test_requires_update_permission_for_state_changes(self, client, test_engine):
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("enrollments.view", "enrollments.create"),
        )
        token = _login(client, "creator@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        created = client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token))
        assert created.status_code == 201, created.text
        enrollment_id = created.json()["id"]
        resp = client.post(
            f"/enrollments/{enrollment_id}/activate", headers=_auth(token),
        )
        assert resp.status_code == 403


class TestEnrollmentsLifecycle:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _login(client, "admin@example.com", "password1")
        token = _switch(client, token, SCHOOL_A)
        return client, token

    def _create(self, client, token, **overrides):
        payload = {**ENROLLMENT_PAYLOAD, **overrides}
        resp = client.post("/enrollments", json=payload, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        return resp.json()

    def test_create_enrollment(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        assert enrollment["status"] == "PENDING"
        assert enrollment["version"] == 1
        assert enrollment["group_id"] == "group-1"
        assert enrollment["current_group_id"] == "group-1"
        assert enrollment["school_id"] == SCHOOL_A
        assert enrollment["tenant_id"] == SCHOOL_A
        assert enrollment["subject_id"] == "subject-1"
        assert enrollment["level_code"] == "L1"

    def test_create_without_group_waiting_placement(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(
            client, token, group_id=None, initial_status="WAITING_PLACEMENT",
        )
        assert enrollment["status"] == "WAITING_PLACEMENT"
        assert enrollment["group_id"] is None

    def test_create_rejects_invalid_initial_status(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/enrollments",
            json={**ENROLLMENT_PAYLOAD, "initial_status": "ACTIVE"},
            headers=_auth(token),
        )
        assert resp.status_code == 422

    def test_get_and_list(self, admin_ctx):
        client, token = admin_ctx
        created = self._create(client, token)
        resp = client.get(f"/enrollments/{created['id']}", headers=_auth(token))
        assert resp.status_code == 200
        assert resp.json()["id"] == created["id"]

        resp = client.get("/enrollments", headers=_auth(token))
        assert len(resp.json()) == 1

        resp = client.get("/enrollments?status=PENDING", headers=_auth(token))
        assert len(resp.json()) == 1
        resp = client.get("/enrollments?status=ACTIVE", headers=_auth(token))
        assert len(resp.json()) == 0
        resp = client.get("/enrollments?status=BOGUS", headers=_auth(token))
        assert resp.status_code == 422

        resp = client.get("/enrollments?student_id=student-1", headers=_auth(token))
        assert len(resp.json()) == 1

    def test_activate_requires_group_422(self, admin_ctx):
        """Legacy parity: activate without a group was 422 (GroupRequired)."""
        client, token = admin_ctx
        enrollment = self._create(client, token, group_id=None)
        resp = client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_assign_group_then_activate(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token, group_id=None)
        resp = client.post(
            f"/enrollments/{enrollment['id']}/assign-group",
            json={"group_id": "group-9"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["group_id"] == "group-9"
        assert resp.json()["status"] == "PENDING"
        assert resp.json()["version"] == 2

        resp = client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "ACTIVE"
        assert resp.json()["version"] == 3

    def test_reassign_group_stay_active(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/assign-group",
            json={"group_id": "group-2"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["group_id"] == "group-2"
        assert resp.json()["status"] == "ACTIVE"

    def test_pause_resume_cycle(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )

        resp = client.post(
            f"/enrollments/{enrollment['id']}/pause", headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "PAUSED"

        resp = client.post(
            f"/enrollments/{enrollment['id']}/resume", headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "ACTIVE"

    def test_resume_from_pending_conflicts(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        resp = client.post(
            f"/enrollments/{enrollment['id']}/resume", headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_complete_from_active(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/complete", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "COMPLETED"



    def test_promote(self, admin_ctx):
        """ADR-029 §7.2 — promote is terminal; no re-enrollment row."""
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/promote",
            json={"next_level_code": "L2", "next_level_name": "Level Two"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "PROMOTED"
        assert resp.json()["id"] == enrollment["id"]

        enrollments = client.get("/enrollments", headers=_auth(token)).json()
        assert len(enrollments) == 1

    def test_withdraw(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/withdraw",
            json={"reason": "left school"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "WITHDRAWN"

    def test_fail(self, admin_ctx):
        """ADR-029 §7.2 — fail is terminal; no re-enrollment row."""
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/fail",
            json={"reason": "academic"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "FAILED"
        assert resp.json()["id"] == enrollment["id"]

        enrollments = client.get("/enrollments", headers=_auth(token)).json()
        assert len(enrollments) == 1

    def test_cancel_on_active_dispatches_withdraw(self, admin_ctx):
        """ADR-029 §7.4 accepted equivalence: active-cancel -> WITHDRAWN."""
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/cancel",
            json={"reason": "cancelled while active"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "WITHDRAWN"

    def test_cancel_on_pending(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        resp = client.post(
            f"/enrollments/{enrollment['id']}/cancel", json={}, headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "CANCELLED"

    def test_transfer_group_terminal(self, admin_ctx):
        """ADR-029 §7.2 — transfer-group is terminal; no re-enrollment row."""
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/transfer-group",
            json={"group_id": "group-9"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["id"] == enrollment["id"]
        assert resp.json()["status"] == "TRANSFERRED"
        assert len(client.get("/enrollments", headers=_auth(token)).json()) == 1

    def test_duplicate_open_enrollment_conflicts(self, admin_ctx):
        client, token = admin_ctx
        self._create(client, token)
        resp = client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_invalid_transition_conflicts(self, admin_ctx):
        client, token = admin_ctx
        enrollment = self._create(client, token)
        client.post(
            f"/enrollments/{enrollment['id']}/cancel", json={}, headers=_auth(token),
        )
        resp = client.post(
            f"/enrollments/{enrollment['id']}/activate", headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_not_found(self, admin_ctx):
        client, token = admin_ctx
        assert client.get("/enrollments/nope", headers=_auth(token)).status_code == 404
        resp = client.post(
            "/enrollments/nope/activate", headers=_auth(token),
        )
        assert resp.status_code == 404


class TestEnrollmentsTenantIsolation:
    @pytest.fixture
    def two_tenants(self, client, test_engine):
        _provision_user(
            test_engine, "admin-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_a = _switch(client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A)
        token_b = _switch(client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B)
        return client, token_a, token_b

    def test_cross_tenant_read_is_forbidden(self, two_tenants):
        client, token_a, token_b = two_tenants
        resp = client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_a))
        enrollment_id = resp.json()["id"]

        assert client.get(
            f"/enrollments/{enrollment_id}", headers=_auth(token_b),
        ).status_code == 403
        assert client.post(
            f"/enrollments/{enrollment_id}/activate", headers=_auth(token_b),
        ).status_code == 403

    def test_list_is_tenant_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        client.post("/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_a))
        client.post(
            "/enrollments", json={**ENROLLMENT_PAYLOAD, "student_id": "student-2"},
            headers=_auth(token_b),
        )
        resp_a = client.get("/enrollments", headers=_auth(token_a)).json()
        resp_b = client.get("/enrollments", headers=_auth(token_b)).json()
        assert [e["student_id"] for e in resp_a] == ["student-1"]
        assert [e["student_id"] for e in resp_b] == ["student-2"]

    def test_open_invariant_is_per_tenant(self, two_tenants):
        client, token_a, token_b = two_tenants
        assert client.post(
            "/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_a),
        ).status_code == 201
        # same student+subject in another tenant is allowed
        assert client.post(
            "/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_b),
        ).status_code == 201
        # duplicate in tenant B is rejected
        assert client.post(
            "/enrollments", json=ENROLLMENT_PAYLOAD, headers=_auth(token_b),
        ).status_code == 409
