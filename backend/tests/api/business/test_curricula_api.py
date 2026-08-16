"""ADR-044 Phase 1 (Q1) — Curricula API end-to-end tests.

Covers: authorization gates (curriculum.view/create/update/delete),
parent-program same-tenant validation (400), per-program code uniqueness
(409), boolean is_active (plain PUT field), delete guard (a curriculum
with levels → 409), tenant isolation (403 cross-tenant), and list filter
by program_id.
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

CURRICULUM_PAYLOAD = {"code": "CUR-1", "name": "Curriculum One", "program_id": "prog-a"}

ADMIN_CODES = (
    "curriculum.view", "curriculum.create", "curriculum.update",
    "curriculum.delete",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_curricula_api.db"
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


def _seed_programs(engine, tenant_id: str = SCHOOL_A) -> None:
    from app.models.program import Program

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    session = Session(engine)
    try:
        session.add(
            Program(
                id=f"prog-{suffix}", school_id=tenant_id,
                tenant_id=tenant_id, version=1,
                code=f"P{suffix.upper()}", name="Prog",
            )
        )
        session.commit()
    finally:
        session.close()


class TestCurriculaAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/curricula").status_code == 401
        assert client.post("/curricula", json=CURRICULUM_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/curricula", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("curriculum.view",),
        )
        token = _switch(
            client, _login(client, "reader@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_update_permission(self, client, test_engine):
        _seed_programs(test_engine)
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("curriculum.view", "curriculum.create"),
        )
        token = _switch(
            client, _login(client, "creator@example.com", "password1"), SCHOOL_A,
        )
        cid = client.post(
            "/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/curricula/{cid}", json={"name": "X"}, headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_delete_permission(self, client, test_engine):
        _seed_programs(test_engine)
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        cid = client.post(
            "/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("curriculum.view",),
        )
        vt = _switch(
            client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A,
        )
        resp = client.delete(f"/curricula/{cid}", headers=_auth(vt))
        assert resp.status_code == 403


class TestCurriculaCrud:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _seed_programs(test_engine)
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
        resp = client.post(
            "/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["school_id"] == SCHOOL_A
        assert body["program_id"] == "prog-a"
        assert body["code"] == "CUR-1"
        assert body["is_active"] is True
        cid = body["id"]
        got = client.get(f"/curricula/{cid}", headers=_auth(token))
        assert got.status_code == 200
        assert got.json()["name"] == "Curriculum One"

    def test_list_scoped_and_filtered(self, admin_ctx, test_engine):
        client, token = admin_ctx
        client.post("/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token))
        client.post(
            "/curricula",
            json={**CURRICULUM_PAYLOAD, "code": "CUR-2", "name": "Two"},
            headers=_auth(token),
        )
        # second program with its own curriculum
        session = Session(test_engine)
        try:
            from app.models.program import Program

            session.add(
                Program(
                    id="prog-a2", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, code="PA2", name="Prog 2",
                )
            )
            session.commit()
        finally:
            session.close()
        client.post(
            "/curricula",
            json={**CURRICULUM_PAYLOAD, "code": "CUR-3", "program_id": "prog-a2"},
            headers=_auth(token),
        )
        all_rows = client.get("/curricula", headers=_auth(token)).json()
        assert sorted(c["code"] for c in all_rows) == ["CUR-1", "CUR-2", "CUR-3"]
        filtered = client.get(
            "/curricula?program_id=prog-a", headers=_auth(token),
        ).json()
        assert [c["code"] for c in filtered] == ["CUR-1", "CUR-2"]

    def test_update_details_and_is_active_toggle(self, admin_ctx):
        client, token = admin_ctx
        cid = client.post(
            "/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/curricula/{cid}",
            json={"name": "Curriculum One Plus", "is_active": False},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["name"] == "Curriculum One Plus"
        assert body["is_active"] is False

    def test_create_with_missing_program_400(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/curricula",
            json={**CURRICULUM_PAYLOAD, "program_id": "ghost"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text

    def test_duplicate_code_in_program_409(self, admin_ctx):
        client, token = admin_ctx
        client.post("/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token))
        resp = client.post(
            "/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_same_code_other_program_allowed(self, admin_ctx, test_engine):
        client, token = admin_ctx
        session = Session(test_engine)
        try:
            from app.models.program import Program

            session.add(
                Program(
                    id="prog-a2", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, code="PA2", name="Prog 2",
                )
            )
            session.commit()
        finally:
            session.close()
        a = client.post("/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token))
        b = client.post(
            "/curricula",
            json={**CURRICULUM_PAYLOAD, "program_id": "prog-a2"},
            headers=_auth(token),
        )
        assert a.status_code == 201 and b.status_code == 201

    def test_delete_unreferenced_204_then_404(self, admin_ctx):
        client, token = admin_ctx
        cid = client.post(
            "/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.delete(f"/curricula/{cid}", headers=_auth(token))
        assert resp.status_code == 204, resp.text
        assert client.get(f"/curricula/{cid}", headers=_auth(token)).status_code == 404

    def test_delete_referenced_by_level_409(self, admin_ctx, test_engine):
        client, token = admin_ctx
        cid = client.post(
            "/curricula", json=CURRICULUM_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        with test_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO levels (id, school_id, curriculum_id, code, name, "
                    "display_order, is_active, created_at, updated_at, tenant_id, "
                    "version) VALUES ('lvl-1', :tid, :cid, 'L1', 'L', 1, 1, "
                    "'2026-01-01 00:00:00', '2026-01-01 00:00:00', :tid, 1)"
                ),
                {"tid": SCHOOL_A, "cid": cid},
            )
        resp = client.delete(f"/curricula/{cid}", headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_unknown_curriculum_404(self, admin_ctx):
        client, token = admin_ctx
        resp = client.get("/curricula/nope", headers=_auth(token))
        assert resp.status_code == 404


class TestCurriculaTenantIsolation:
    @pytest.fixture
    def two_tenants(self, client, test_engine):
        _seed_programs(test_engine, SCHOOL_A)
        _seed_programs(test_engine, SCHOOL_B)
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
        cid = client.post(
            "/curricula",
            json={"code": "CUR-1", "name": "One", "program_id": "prog-a"},
            headers=_auth(token_a),
        ).json()["id"]
        resp = client.get(f"/curricula/{cid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_list_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        client.post(
            "/curricula",
            json={"code": "CUR-1", "name": "One", "program_id": "prog-a"},
            headers=_auth(token_a),
        )
        client.post(
            "/curricula",
            json={"code": "CUR-2", "name": "Two", "program_id": "prog-b"},
            headers=_auth(token_b),
        )
        list_a = client.get("/curricula", headers=_auth(token_a)).json()
        list_b = client.get("/curricula", headers=_auth(token_b)).json()
        assert [c["code"] for c in list_a] == ["CUR-1"]
        assert [c["code"] for c in list_b] == ["CUR-2"]

    def test_cross_tenant_delete_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        cid = client.post(
            "/curricula",
            json={"code": "CUR-1", "name": "One", "program_id": "prog-a"},
            headers=_auth(token_a),
        ).json()["id"]
        resp = client.delete(f"/curricula/{cid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_parent_program_400(self, two_tenants):
        client, token_a, token_b = two_tenants
        # prog-a belongs to tenant A — creating a curriculum under it as B
        resp = client.post(
            "/curricula",
            json={"code": "CUR-1", "name": "One", "program_id": "prog-a"},
            headers=_auth(token_b),
        )
        assert resp.status_code == 400, resp.text
