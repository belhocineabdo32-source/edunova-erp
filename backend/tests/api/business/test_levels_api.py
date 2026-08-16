"""BCMP-004 (Level BC) — levels API end-to-end tests (ADR-031 §4.3/§5/§10)
reconciled to ADR-044 Phase 1 (Q2): Curriculum is the authoritative parent
of Level (supersedes the program-owned level; governance: ADR-044 §11 Q2).

Covers (5 endpoints / same schemas / same permission codes): authorization
gates (levels.view/create/update/delete), parent-curriculum same-tenant
validation (400), per-curriculum code uniqueness (409), boolean is_active
(plain PUT field), delete guard R-3 (409 referenced), tenant isolation
(403 cross-tenant), and reparenting validation (400 cross-tenant /
same-tenant success).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

LEVEL_PAYLOAD = {"code": "L-001", "name": "Level One", "curriculum_id": "cur-a"}

ADMIN_CODES = ("levels.view", "levels.create", "levels.update", "levels.delete")


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_levels_api.db"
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
        for table in reversed(Base.metadata.sorted_tables):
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


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _seed_curricula(engine, tenant_id: str = SCHOOL_A) -> None:
    """ADR-044 Phase 1 (Q2): levels are created under curricula — seed a
    Program + Curriculum pair (Level → Curriculum → Program)."""
    from app.models.curriculum import Curriculum
    from app.models.program import Program

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    session = Session(engine)
    try:
        session.add_all(
            [
                Program(
                    id=f"prog-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    code=f"P{suffix.upper()}", name="Prog",
                ),
                Curriculum(
                    id=f"cur-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    program_id=f"prog-{suffix}",
                    code="CUR", name="Default",
                ),
            ]
        )
        session.commit()
    finally:
        session.close()


class TestLevelsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/levels").status_code == 401
        assert client.post("/levels", json=LEVEL_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/levels", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("levels.view",),
        )
        token = _switch(
            client, _login(client, "reader@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 403

    def test_requires_update_permission(self, client, test_engine):
        _seed_curricula(test_engine)
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("levels.view", "levels.create"),
        )
        token = _switch(
            client, _login(client, "creator@example.com", "password1"), SCHOOL_A,
        )
        lid = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.put(
            f"/levels/{lid}", json={"name": "X"}, headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_delete_permission(self, client, test_engine):
        _seed_curricula(test_engine)
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        lid = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token)).json()["id"]
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("levels.view",),
        )
        vt = _switch(
            client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A,
        )
        resp = client.delete(f"/levels/{lid}", headers=_auth(vt))
        assert resp.status_code == 403


class TestLevelsCrud:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _seed_curricula(test_engine)
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token

    def test_create_and_get(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["school_id"] == SCHOOL_A
        assert body["curriculum_id"] == "cur-a"
        assert body["code"] == "L-001"
        assert body["is_active"] is True
        lid = body["id"]
        got = client.get(f"/levels/{lid}", headers=_auth(token))
        assert got.status_code == 200
        assert got.json()["name"] == "Level One"

    def test_list_scoped(self, admin_ctx):
        client, token = admin_ctx
        client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token))
        client.post(
            "/levels",
            json={**LEVEL_PAYLOAD, "code": "L-002", "name": "Level Two"},
            headers=_auth(token),
        )
        resp = client.get("/levels", headers=_auth(token))
        assert resp.status_code == 200
        assert [row["code"] for row in resp.json()] == ["L-001", "L-002"]

    def test_list_filtered_by_curriculum(self, admin_ctx):
        client, token = admin_ctx
        client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token))
        client.post(
            "/levels",
            json={**LEVEL_PAYLOAD, "code": "L-002", "curriculum_id": "cur-a2"},
            headers=_auth(token),
        )
        resp = client.get("/levels?curriculum_id=cur-a", headers=_auth(token))
        assert resp.status_code == 200
        assert [row["code"] for row in resp.json()] == ["L-001"]

    def test_update_details_and_is_active_toggle(self, admin_ctx):
        client, token = admin_ctx
        lid = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.put(
            f"/levels/{lid}",
            json={"name": "Level One Plus", "is_active": False},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["name"] == "Level One Plus"
        assert body["is_active"] is False

    def test_create_with_missing_parent_400(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/levels",
            json={**LEVEL_PAYLOAD, "curriculum_id": "ghost"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text

    def test_duplicate_code_in_curriculum_409(self, admin_ctx):
        client, token = admin_ctx
        client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token))
        resp = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_same_code_other_curriculum_allowed(self, admin_ctx, test_engine):
        client, token = admin_ctx
        session = Session(test_engine)
        try:
            from app.models.curriculum import Curriculum

            session.add(
                Curriculum(
                    id="cur-a2", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, program_id="prog-a",
                    code="CUR2", name="Curr 2",
                )
            )
            session.commit()
        finally:
            session.close()
        a = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token))
        b = client.post(
            "/levels",
            json={**LEVEL_PAYLOAD, "curriculum_id": "cur-a2"},
            headers=_auth(token),
        )
        assert a.status_code == 201 and b.status_code == 201

    def test_reparent_same_tenant_200(self, admin_ctx, test_engine):
        client, token = admin_ctx
        session = Session(test_engine)
        try:
            from app.models.curriculum import Curriculum

            session.add(
                Curriculum(
                    id="cur-a2", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, program_id="prog-a",
                    code="CUR2", name="Curr 2",
                )
            )
            session.commit()
        finally:
            session.close()
        lid = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.put(
            f"/levels/{lid}",
            json={"curriculum_id": "cur-a2"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["curriculum_id"] == "cur-a2"

    def test_delete_unreferenced_204_then_404(self, admin_ctx):
        client, token = admin_ctx
        lid = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.delete(f"/levels/{lid}", headers=_auth(token))
        assert resp.status_code == 204, resp.text
        assert client.get(f"/levels/{lid}", headers=_auth(token)).status_code == 404

    def test_delete_referenced_by_enrollment_409(self, admin_ctx, test_engine):
        client, token = admin_ctx
        lid = client.post("/levels", json=LEVEL_PAYLOAD, headers=_auth(token)).json()["id"]
        with test_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO enrollments (id, school_id, tenant_id, "
                    "level_id, student_id, subject_id, program_id, "
                    "level_code, level_name, status, version, created_at, "
                    "updated_at) VALUES ('e-1', :tid, :tid, :lid, 's', 'x', "
                    "'prog-a', '', '', 'ACTIVE', 1, "
                    "'2026-01-01 00:00:00', '2026-01-01 00:00:00')"
                ),
                {"tid": SCHOOL_A, "lid": lid},
            )
        resp = client.delete(f"/levels/{lid}", headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_unknown_level_404(self, admin_ctx):
        client, token = admin_ctx
        resp = client.get("/levels/nope", headers=_auth(token))
        assert resp.status_code == 404


class TestLevelsTenantIsolation:
    @pytest.fixture
    def two_tenants(self, client, test_engine):
        _seed_curricula(test_engine, SCHOOL_A)
        _seed_curricula(test_engine, SCHOOL_B)
        _provision_user(
            test_engine, "admin-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_a = _switch(
            client, _login(client, "admin-a@example.com", "password1"), SCHOOL_A,
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )
        return client, token_a, token_b

    def test_cross_tenant_get_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        lid = client.post(
            "/levels",
            json={"code": "L-001", "name": "One", "curriculum_id": "cur-a"},
            headers=_auth(token_a),
        ).json()["id"]
        resp = client.get(f"/levels/{lid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_list_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        client.post(
            "/levels",
            json={"code": "L-001", "name": "One", "curriculum_id": "cur-a"},
            headers=_auth(token_a),
        )
        client.post(
            "/levels",
            json={"code": "L-002", "name": "Two", "curriculum_id": "cur-b"},
            headers=_auth(token_b),
        )
        list_a = client.get("/levels", headers=_auth(token_a)).json()
        list_b = client.get("/levels", headers=_auth(token_b)).json()
        assert [row["code"] for row in list_a] == ["L-001"]
        assert [row["code"] for row in list_b] == ["L-002"]

    def test_cross_tenant_delete_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        lid = client.post(
            "/levels",
            json={"code": "L-001", "name": "One", "curriculum_id": "cur-a"},
            headers=_auth(token_a),
        ).json()["id"]
        resp = client.delete(f"/levels/{lid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_parent_400(self, two_tenants):
        client, token_a, token_b = two_tenants
        # cur-a belongs to tenant A — creating a level under it as tenant B
        resp = client.post(
            "/levels",
            json={"code": "L-001", "name": "One", "curriculum_id": "cur-a"},
            headers=_auth(token_b),
        )
        assert resp.status_code == 400, resp.text

    def test_reparent_to_other_tenant_curriculum_400(self, two_tenants):
        client, token_a, token_b = two_tenants
        lid = client.post(
            "/levels",
            json={"code": "L-001", "name": "One", "curriculum_id": "cur-a"},
            headers=_auth(token_a),
        ).json()["id"]
        resp = client.put(
            f"/levels/{lid}",
            json={"curriculum_id": "cur-b"},
            headers=_auth(token_a),
        )
        assert resp.status_code == 400, resp.text
