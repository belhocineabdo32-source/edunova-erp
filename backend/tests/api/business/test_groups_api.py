"""BCMP-003 (Group BC) — groups API end-to-end tests (ADR-030 §5).

Covers: authorization gates (groups.view/create/update/delete), tenant
isolation (403 cross-tenant, scoped lists), legacy surface parity (5
endpoints), additive status-transition endpoint (POST /groups/{id}/status),
lifecycle matrix enforcement (422), delete guard (409 referenced /
PLANNING-only 422), code uniqueness (409), level↔program consistency (400),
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

GROUP_PAYLOAD = {
    "code": "G-001",
    "name": "Alpha",
    "branch": None,
    "min_capacity": 5,
    "max_capacity": 20,
    "subject_id": "subject-a",
    "program_id": "program-a",
    "level_id": "level-a",
}


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_groups.db"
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
            role_name = f"role-{tenant_id}-{email.split('@')[0]}"
            role = role_repo.get_by_name(role_name)
            if role is None:
                role = Role.create(
                    name=role_name,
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


def _seed_refs(engine, tenant_id: str = SCHOOL_A) -> None:
    from app.models.curriculum import Curriculum
    from app.models.level import Level
    from app.models.program import Program
    from app.models.subject import Subject

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    session = Session(engine)
    try:
        session.add_all(
            [
                Subject(id=f"subject-{suffix}", school_id=tenant_id,
                        code=f"SUB{suffix.upper()}", name="Math"),
                Program(id=f"program-{suffix}", school_id=tenant_id,
                        code=f"P{suffix.upper()}", name="Prog"),
                # ADR-044 Phase 1 (Q2): Level is Curriculum-scoped.
                Curriculum(id=f"curriculum-{suffix}", school_id=tenant_id,
                           tenant_id=tenant_id, version=1,
                           program_id=f"program-{suffix}",
                           code="CUR", name="Default"),
                Level(id=f"level-{suffix}", school_id=tenant_id,
                      curriculum_id=f"curriculum-{suffix}",
                      code=f"L{suffix.upper()}", name="Level One"),
            ]
        )
        session.commit()
    finally:
        session.close()


ADMIN_CODES = (
    "groups.view", "groups.create", "groups.update", "groups.delete",
)


class TestGroupsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/groups").status_code == 401
        assert client.post("/groups", json=GROUP_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(client, _login(client, "viewer@example.com", "password1"), SCHOOL_A)
        assert client.get("/groups", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("groups.view",),
        )
        token = _switch(client, _login(client, "reader@example.com", "password1"), SCHOOL_A)
        resp = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 403

    def test_requires_update_permission_for_status(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("groups.view", "groups.create"),
        )
        token = _switch(client, _login(client, "creator@example.com", "password1"), SCHOOL_A)
        created = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert created.status_code == 201, created.text
        resp = client.post(
            f"/groups/{created.json()['id']}/status",
            json={"status": "OPEN"},
            headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_delete_permission(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(client, _login(client, "admin@example.com", "password1"), SCHOOL_A)
        created = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert created.status_code == 201, created.text
        _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A
        )
        # same user has delete; test a view-only principal instead
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("groups.view",),
        )
        vt = _switch(client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A)
        resp = client.delete(
            f"/groups/{created.json()['id']}", headers=_auth(vt),
        )
        assert resp.status_code == 403


class TestGroupsCrud:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(client, _login(client, "admin@example.com", "password1"), SCHOOL_A)
        return client, token

    def test_create_and_get(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["status"] == "PLANNING"
        assert body["school_id"] == SCHOOL_A
        assert body["code"] == "G-001"
        assert body["version"] == 1
        gid = body["id"]
        got = client.get(f"/groups/{gid}", headers=_auth(token))
        assert got.status_code == 200
        assert got.json()["name"] == "Alpha"

    def test_list_scoped(self, admin_ctx):
        client, token = admin_ctx
        client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "code": "G-002", "name": "Beta"},
            headers=_auth(token),
        )
        resp = client.get("/groups", headers=_auth(token))
        assert resp.status_code == 200
        assert [g["code"] for g in resp.json()] == ["G-001", "G-002"]

    def test_update_details(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.put(
            f"/groups/{gid}",
            json={"name": "Alpha Plus", "max_capacity": 25},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["name"] == "Alpha Plus"
        assert body["max_capacity"] == 25
        assert body["version"] == 2

    def test_update_status_via_put_and_transition_endpoint(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        # PUT status (legacy parity) — PLANNING -> OPEN ratified
        resp = client.put(f"/groups/{gid}", json={"status": "OPEN"}, headers=_auth(token))
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "OPEN"
        # additive endpoint — OPEN -> ACTIVE ratified
        resp = client.post(
            f"/groups/{gid}/status", json={"status": "ACTIVE"}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "ACTIVE"

    def test_rejected_transition_422(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        # PLANNING -> ACTIVE skips OPEN — rejected (422)
        resp = client.post(
            f"/groups/{gid}/status", json={"status": "ACTIVE"}, headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text
        assert "Cannot transition" in resp.json()["message"]

    def test_duplicate_code_409(self, admin_ctx):
        client, token = admin_ctx
        client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        resp = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_level_program_mismatch_400(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "level_id": "level-999"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text

    def test_capacity_invariant_422(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/groups",
            json={**GROUP_PAYLOAD, "min_capacity": 30, "max_capacity": 5},
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_delete_planning_204(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.delete(f"/groups/{gid}", headers=_auth(token))
        assert resp.status_code == 204, resp.text
        assert client.get(f"/groups/{gid}", headers=_auth(token)).status_code == 404

    def test_delete_non_planning_422(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        client.post(f"/groups/{gid}/status", json={"status": "OPEN"}, headers=_auth(token))
        resp = client.delete(f"/groups/{gid}", headers=_auth(token))
        assert resp.status_code == 422, resp.text

    def test_delete_referenced_409(self, admin_ctx, test_engine):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        with test_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO lessons (id, group_id, tenant_id, "
                    "lesson_number, level_code, program_code, teacher_id, "
                    "teacher_name, status, version, created_at, "
                    "updated_at) "
                    "VALUES ('l1', :gid, :tenant, 1, '', '', '', '', "
                    "'SCHEDULED', 1, :now, :now)"
                ),
                {"gid": gid, "tenant": SCHOOL_A,
                 "now": datetime.now(timezone.utc)},
            )
        resp = client.delete(f"/groups/{gid}", headers=_auth(token))
        assert resp.status_code == 409, resp.text
        assert "referenced" in resp.json()["message"]

    def test_optimistic_concurrency_visible(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        client.put(f"/groups/{gid}", json={"name": "A"}, headers=_auth(token))
        client.put(f"/groups/{gid}", json={"name": "B"}, headers=_auth(token))
        body = client.get(f"/groups/{gid}", headers=_auth(token)).json()
        assert body["version"] == 3

    def test_full_lifecycle_flow(self, admin_ctx):
        client, token = admin_ctx
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token)).json()["id"]
        for target in ("OPEN", "ACTIVE", "PAUSED", "ACTIVE", "COMPLETED", "ARCHIVED"):
            resp = client.post(
                f"/groups/{gid}/status", json={"status": target}, headers=_auth(token),
            )
            assert resp.status_code == 200, f"{target}: {resp.text}"
            assert resp.json()["status"] == target
        # ARCHIVED is terminal — every further write rejected
        resp = client.post(
            f"/groups/{gid}/status", json={"status": "OPEN"}, headers=_auth(token),
        )
        assert resp.status_code == 422


class TestGroupsTenantIsolation:
    @pytest.fixture
    def two_tenants(self, client, test_engine):
        _seed_refs(test_engine, SCHOOL_A)
        _seed_refs(test_engine, SCHOOL_B)
        _provision_user(
            test_engine, "admin-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_a = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B
        )
        return client, token_a, token_b

    def test_cross_tenant_get_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token_a)).json()["id"]
        resp = client.get(f"/groups/{gid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_list_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        payload_b = {**GROUP_PAYLOAD,
                     "subject_id": "subject-b", "program_id": "program-b",
                     "level_id": "level-b"}
        client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token_a))
        client.post(
            "/groups",
            json={**payload_b, "code": "G-B1"},
            headers=_auth(token_b),
        )
        assert [g["code"] for g in client.get("/groups", headers=_auth(token_a)).json()] == ["G-001"]
        assert [g["code"] for g in client.get("/groups", headers=_auth(token_b)).json()] == ["G-B1"]

    def test_cross_tenant_delete_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        gid = client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token_a)).json()["id"]
        resp = client.delete(f"/groups/{gid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_same_code_allowed(self, two_tenants):
        client, token_a, token_b = two_tenants
        payload_b = {**GROUP_PAYLOAD,
                     "subject_id": "subject-b", "program_id": "program-b",
                     "level_id": "level-b"}
        assert client.post("/groups", json=GROUP_PAYLOAD, headers=_auth(token_a)).status_code == 201
        resp = client.post("/groups", json=payload_b, headers=_auth(token_b))
        assert resp.status_code == 201, resp.text
