"""ADR-044 Phase 1 (Q3) — Scopes API end-to-end tests.

Covers: authorization gates (scopes.view/create/update/delete),
parent-level same-tenant validation (400), per-level code uniqueness
(409), boolean is_active (plain PUT field), deletion (no children — no
reference gate), tenant isolation (403 cross-tenant), and list filter
by level_id. The Scope domain is academic curriculum scope — NOT the
lesson-level unit_number label.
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

SCOPE_PAYLOAD = {"code": "U-01", "name": "Unit 1", "level_id": "lvl-a"}

ADMIN_CODES = (
    "scopes.view", "scopes.create", "scopes.update", "scopes.delete",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_scopes_api.db"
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


def _seed_chain(engine, tenant_id: str = SCHOOL_A) -> None:
    """ADR-044 Phase 1: Program → Curriculum → Level chain for scope parents."""
    from app.models.curriculum import Curriculum
    from app.models.level import Level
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
                Level(
                    id=f"lvl-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    curriculum_id=f"cur-{suffix}",
                    code=f"L{suffix.upper()}", name="Level One",
                ),
            ]
        )
        session.commit()
    finally:
        session.close()


class TestScopesAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/scopes").status_code == 401
        assert client.post("/scopes", json=SCOPE_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/scopes", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("scopes.view",),
        )
        token = _switch(
            client, _login(client, "reader@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post("/scopes", json=SCOPE_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 403

    def test_requires_update_permission(self, client, test_engine):
        _seed_chain(test_engine)
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("scopes.view", "scopes.create"),
        )
        token = _switch(
            client, _login(client, "creator@example.com", "password1"), SCHOOL_A,
        )
        sid = client.post(
            "/scopes", json=SCOPE_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/scopes/{sid}", json={"name": "X"}, headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_delete_permission(self, client, test_engine):
        _seed_chain(test_engine)
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        sid = client.post(
            "/scopes", json=SCOPE_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("scopes.view",),
        )
        vt = _switch(
            client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A,
        )
        resp = client.delete(f"/scopes/{sid}", headers=_auth(vt))
        assert resp.status_code == 403


class TestScopesCrud:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _seed_chain(test_engine)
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
        resp = client.post("/scopes", json=SCOPE_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["school_id"] == SCHOOL_A
        assert body["level_id"] == "lvl-a"
        assert body["code"] == "U-01"
        assert body["is_active"] is True
        sid = body["id"]
        got = client.get(f"/scopes/{sid}", headers=_auth(token))
        assert got.status_code == 200
        assert got.json()["name"] == "Unit 1"

    def test_list_scoped_and_filtered(self, admin_ctx, test_engine):
        client, token = admin_ctx
        client.post("/scopes", json=SCOPE_PAYLOAD, headers=_auth(token))
        client.post(
            "/scopes",
            json={**SCOPE_PAYLOAD, "code": "U-02", "name": "Unit 2"},
            headers=_auth(token),
        )
        # second level with its own scope (same curriculum)
        session = Session(test_engine)
        try:
            from app.models.level import Level

            session.add(
                Level(
                    id="lvl-a2", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, curriculum_id="cur-a",
                    code="L2", name="Level Two",
                )
            )
            session.commit()
        finally:
            session.close()
        client.post(
            "/scopes",
            json={**SCOPE_PAYLOAD, "code": "U-03", "level_id": "lvl-a2"},
            headers=_auth(token),
        )
        all_rows = client.get("/scopes", headers=_auth(token)).json()
        assert sorted(s["code"] for s in all_rows) == ["U-01", "U-02", "U-03"]
        filtered = client.get(
            "/scopes?level_id=lvl-a", headers=_auth(token),
        ).json()
        assert [s["code"] for s in filtered] == ["U-01", "U-02"]

    def test_update_details_and_is_active_toggle(self, admin_ctx):
        client, token = admin_ctx
        sid = client.post(
            "/scopes", json=SCOPE_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.put(
            f"/scopes/{sid}",
            json={"name": "Unit One Plus", "is_active": False},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["name"] == "Unit One Plus"
        assert body["is_active"] is False

    def test_create_with_missing_level_400(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post(
            "/scopes",
            json={**SCOPE_PAYLOAD, "level_id": "ghost"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text

    def test_duplicate_code_in_level_409(self, admin_ctx):
        client, token = admin_ctx
        client.post("/scopes", json=SCOPE_PAYLOAD, headers=_auth(token))
        resp = client.post("/scopes", json=SCOPE_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 409, resp.text

    def test_same_code_other_level_allowed(self, admin_ctx, test_engine):
        client, token = admin_ctx
        session = Session(test_engine)
        try:
            from app.models.level import Level

            session.add(
                Level(
                    id="lvl-a2", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, curriculum_id="cur-a",
                    code="L2", name="Level Two",
                )
            )
            session.commit()
        finally:
            session.close()
        a = client.post("/scopes", json=SCOPE_PAYLOAD, headers=_auth(token))
        b = client.post(
            "/scopes",
            json={**SCOPE_PAYLOAD, "level_id": "lvl-a2"},
            headers=_auth(token),
        )
        assert a.status_code == 201 and b.status_code == 201

    def test_delete_unreferenced_204_then_404(self, admin_ctx):
        client, token = admin_ctx
        sid = client.post(
            "/scopes", json=SCOPE_PAYLOAD, headers=_auth(token),
        ).json()["id"]
        resp = client.delete(f"/scopes/{sid}", headers=_auth(token))
        assert resp.status_code == 204, resp.text
        assert client.get(f"/scopes/{sid}", headers=_auth(token)).status_code == 404

    def test_unknown_scope_404(self, admin_ctx):
        client, token = admin_ctx
        resp = client.get("/scopes/nope", headers=_auth(token))
        assert resp.status_code == 404


class TestScopesTenantIsolation:
    @pytest.fixture
    def two_tenants(self, client, test_engine):
        _seed_chain(test_engine, SCHOOL_A)
        _seed_chain(test_engine, SCHOOL_B)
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
        sid = client.post(
            "/scopes",
            json={"code": "U-01", "name": "One", "level_id": "lvl-a"},
            headers=_auth(token_a),
        ).json()["id"]
        resp = client.get(f"/scopes/{sid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_list_scoped(self, two_tenants):
        client, token_a, token_b = two_tenants
        client.post(
            "/scopes",
            json={"code": "U-01", "name": "One", "level_id": "lvl-a"},
            headers=_auth(token_a),
        )
        client.post(
            "/scopes",
            json={"code": "U-02", "name": "Two", "level_id": "lvl-b"},
            headers=_auth(token_b),
        )
        list_a = client.get("/scopes", headers=_auth(token_a)).json()
        list_b = client.get("/scopes", headers=_auth(token_b)).json()
        assert [s["code"] for s in list_a] == ["U-01"]
        assert [s["code"] for s in list_b] == ["U-02"]

    def test_cross_tenant_delete_403(self, two_tenants):
        client, token_a, token_b = two_tenants
        sid = client.post(
            "/scopes",
            json={"code": "U-01", "name": "One", "level_id": "lvl-a"},
            headers=_auth(token_a),
        ).json()["id"]
        resp = client.delete(f"/scopes/{sid}", headers=_auth(token_b))
        assert resp.status_code == 403, resp.text

    def test_cross_tenant_parent_level_400(self, two_tenants):
        client, token_a, token_b = two_tenants
        # lvl-a belongs to tenant A — creating a scope under it as B
        resp = client.post(
            "/scopes",
            json={"code": "U-01", "name": "One", "level_id": "lvl-a"},
            headers=_auth(token_b),
        )
        assert resp.status_code == 400, resp.text

    def test_reparent_to_other_tenant_level_400(self, two_tenants):
        client, token_a, token_b = two_tenants
        sid = client.post(
            "/scopes",
            json={"code": "U-01", "name": "One", "level_id": "lvl-a"},
            headers=_auth(token_a),
        ).json()["id"]
        resp = client.put(
            f"/scopes/{sid}",
            json={"level_id": "lvl-b"},
            headers=_auth(token_a),
        )
        assert resp.status_code == 400, resp.text
