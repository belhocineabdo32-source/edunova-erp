"""BCMP-012 (Classes BC) — classes API end-to-end tests (ADR-039 §4/§5/§6/§9/§10).

Covers: authorization gates (classes.view/create/update — NO
``classes.delete`` permission; the DELETE verb is not routed -> 405,
ADR-039 R-1), the 4-endpoint surface (list/get/create/update), the
code uniqueness invariant (409 — R-01, dual-enforced), the program /
academic-year same-tenant parity probes (404 — R-02/R-03, re-probed on
update R-08), the ACTIVE <-> INACTIVE lifecycle (deactivate via PUT
``is_active=false`` — delete replacement; reactivation; ``inactive ->
inactive`` -> 400 — no status machine, R-07), tenant isolation
(ownership probe -> 403), and the schema boundary (school_id mirror;
no version/tenant_id exposed; extra fields -> 422; capacity/display_order
boundaries — R-04/R-05).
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

ADMIN_CODES = ("classes.view", "classes.create", "classes.update")
VIEWER_CODES = ("classes.view",)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_classes_api.db"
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
    # The frozen ORM ``academic_years`` table exists WITHOUT the
    # additive columns (BCMP-011 retained the model untouched); apply
    # the additive migration shape (ADR-038 §8 — R-5) exactly as the
    # live migration f6b1a2c3d4e5 does — required by the Classes
    # parity probe (R-03, tenant-scoped read over the anchor table).
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE academic_years "
                 "ADD COLUMN tenant_id VARCHAR(36)")
        )
        conn.execute(
            text("ALTER TABLE academic_years "
                 "ADD COLUMN version INTEGER DEFAULT 1")
        )
        conn.execute(
            text("UPDATE academic_years SET tenant_id = school_id "
                 "WHERE tenant_id IS NULL")
        )
        conn.execute(
            text("UPDATE academic_years SET version = 1 "
                 "WHERE version IS NULL")
        )
        conn.execute(
            text("CREATE INDEX ix_academic_years_tenant_id "
                 "ON academic_years (tenant_id)")
        )
    # The retained ``app.models.class_model`` gains the additive
    # ``tenant_id``/``version`` columns (ADR-039 §8), so
    # ``Base.metadata.create_all`` already created the modernized
    # ``classes`` shape (server defaults ''/1) — no ALTER needed here.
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


def _seed_anchors(engine, tenant_id=SCHOOL_A,
                  program_id="prog-1",
                  academic_year_id="year-1") -> None:
    """FK anchors for the parity probes (R-02/R-03) — school row +
    program + academic-year, all same-tenant (mirrors the migration
    shapes: programs carries tenant_id/version — BCMP-004; academic
    years ALTERed above). School code is tenant-derived (the legacy
    model enforces a unique school ``code`` — no cross-tenant
    collisions in one test DB)."""
    session = Session(engine)
    try:
        session.execute(
            text(
                "INSERT INTO schools (id, name, code, language, "
                "timezone, currency, subscription_plan, is_active, "
                "created_at, updated_at) VALUES (:id, 'School', :code, "
                "'en', 'UTC', 'USD', 'free', 1, '2026-01-01', "
                "'2026-01-01') ON CONFLICT (id) DO NOTHING"
            ),
            {"id": tenant_id, "code": f"SC-{tenant_id[-1]}"},
        )
        session.execute(
            text(
                "INSERT INTO programs (id, school_id, tenant_id, code, "
                "name, description, display_order, is_active, "
                "created_at, updated_at, created_by, updated_by, "
                "version) VALUES (:pid, :t, :t, 'P1', 'Program One', "
                "NULL, 1, 1, '2026-01-01', '2026-01-01', NULL, NULL, "
                "1) ON CONFLICT (id) DO NOTHING"
            ),
            {"pid": program_id, "t": tenant_id},
        )
        session.execute(
            text(
                "INSERT INTO academic_years (id, school_id, tenant_id, "
                "name, start_date, end_date, status, is_current, "
                "created_at, updated_at, version) VALUES (:yid, :t, :t, "
                "'2025-2026', '2025-09-01', '2026-06-30', 'PLANNED', "
                "0, '2026-01-01', '2026-01-01', 1) "
                "ON CONFLICT (id) DO NOTHING"
            ),
            {"yid": academic_year_id, "t": tenant_id},
        )
        session.commit()
    finally:
        session.close()


@pytest.fixture
def admin_ctx(client, test_engine):
    _seed_anchors(test_engine)
    _provision_user(
        test_engine, "admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
    )
    token = _switch(
        client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
    )
    return client, token, test_engine


def _create_payload(**overrides) -> dict:
    payload = {
        "code": "CLAS-01",
        "name": "Grade 10 Alpha",
        "description": "Morning batch",
        "capacity": 30,
        "display_order": 1,
        "program_id": "prog-1",
        "academic_year_id": "year-1",
    }
    payload.update(overrides)
    return payload


def _create_class_api(client, token, **overrides) -> dict:
    resp = client.post(
        "/classes",
        json=_create_payload(**overrides),
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestAuthorization:
    def test_classes_require_authentication(self, client) -> None:
        resp = client.get("/classes")
        assert resp.status_code == 401, resp.text

    def test_list_requires_view_permission(
        self, client, test_engine
    ) -> None:
        _seed_anchors(test_engine)
        _provision_user(
            test_engine, "noclasses@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("attendance.view",),
        )
        token = _switch(
            client,
            _login(client, "noclasses@example.com", "password1"),
            SCHOOL_A,
        )
        resp = client.get("/classes", headers=_auth(token))
        assert resp.status_code == 403, resp.text

    def test_create_requires_create_permission(
        self, client, test_engine
    ) -> None:
        _seed_anchors(test_engine)
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
        )
        token = _switch(
            client,
            _login(client, "viewer@example.com", "password1"),
            SCHOOL_A,
        )
        resp = client.post(
            "/classes", json=_create_payload(), headers=_auth(token)
        )
        assert resp.status_code == 403, resp.text

    def test_update_requires_update_permission(
        self, client, test_engine, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
        )
        viewer = _switch(
            client,
            _login(client, "viewer2@example.com", "password1"),
            SCHOOL_A,
        )
        resp = client.put(
            f"/classes/{body['id']}",
            json={"name": "Renamed"},
            headers=_auth(viewer),
        )
        assert resp.status_code == 403, resp.text

    def test_delete_is_not_routed(self, client, test_engine,
                                  admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        resp = client.delete(
            f"/classes/{body['id']}", headers=_auth(token)
        )
        # ADR-039 R-1: NO DELETE endpoint — deactivation replaces delete.
        assert resp.status_code == 405, resp.text

    def test_no_delete_permission_code_in_seed(self) -> None:
        import scripts.seed_identity_roles as seed_mod

        code = "classes.delete"
        assert all(
            code not in role.get("permissions", [])
            for role in seed_mod.BASELINE_ROLES
        )


class TestCreateClass:
    def test_happy_path(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        assert body["code"] == "CLAS-01"
        assert body["name"] == "Grade 10 Alpha"
        assert body["capacity"] == 30
        assert body["display_order"] == 1
        assert body["program_id"] == "prog-1"
        assert body["academic_year_id"] == "year-1"
        assert body["school_id"] == SCHOOL_A
        assert body["is_active"] is True
        assert "version" not in body  # ConcurrencyToken never exposed
        assert "tenant_id" not in body  # tenant is ambient (ADR-027)

    def test_duplicate_code_is_conflict(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_class_api(client, token)
        resp = client.post(
            "/classes",
            json=_create_payload(code="CLAS-01", name="Other"),
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_missing_program_is_not_found(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/classes",
            json=_create_payload(program_id="prog-missing"),
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text

    def test_missing_academic_year_is_not_found(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/classes",
            json=_create_payload(academic_year_id="year-missing"),
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text

    def test_extra_field_is_rejected(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/classes",
            json=_create_payload(room="unratified-vocabulary"),
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_invalid_capacity_is_rejected(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/classes",
            json=_create_payload(capacity=0),
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_missing_code_is_rejected(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        payload = _create_payload()
        del payload["code"]
        resp = client.post(
            "/classes", json=payload, headers=_auth(token)
        )
        assert resp.status_code == 422, resp.text


class TestListAndGet:
    def test_list_is_tenant_scoped(self, client, test_engine,
                                   admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_class_api(client, token, code="CLAS-01", name="Alpha")
        _create_class_api(client, token, code="CLAS-02", name="Beta")
        # Another tenant's classes must not leak.
        _seed_anchors(
            test_engine, tenant_id=SCHOOL_B,
            program_id="prog-b", academic_year_id="year-b",
        )
        _provision_user(
            test_engine, "adminb@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "adminb@example.com", "password1"),
            SCHOOL_B,
        )
        _create_class_api(
            client, token_b, code="CLAS-X", name="Other",
            program_id="prog-b", academic_year_id="year-b",
        )
        codes = {
            c["code"]
            for c in client.get(
                "/classes", headers=_auth(token)
            ).json()
        }
        assert codes == {"CLAS-01", "CLAS-02"}

    def test_get_by_id_happy_path(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        resp = client.get(f"/classes/{body['id']}", headers=_auth(token))
        assert resp.status_code == 200, resp.text
        assert resp.json()["code"] == "CLAS-01"

    def test_get_missing_is_not_found(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.get("/classes/nope", headers=_auth(token))
        assert resp.status_code == 404, resp.text

    def test_cross_tenant_get_is_forbidden(
        self, client, test_engine, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        _seed_anchors(test_engine, tenant_id=SCHOOL_B)
        _provision_user(
            test_engine, "adminb2@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "adminb2@example.com", "password1"),
            SCHOOL_B,
        )
        resp = client.get(
            f"/classes/{body['id']}", headers=_auth(token_b)
        )
        # ID-008A ownership probe: cross-tenant -> 403, never 404/data.
        assert resp.status_code == 403, resp.text


class TestUpdateClass:
    def test_field_update(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        resp = client.put(
            f"/classes/{body['id']}",
            json={"name": "Grade 10 Beta", "display_order": 5},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        updated = resp.json()
        assert updated["name"] == "Grade 10 Beta"
        assert updated["display_order"] == 5
        assert updated["is_active"] is True

    def test_update_duplicate_code_is_conflict(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_class_api(client, token, code="CLAS-01", name="Alpha")
        other = _create_class_api(client, token, code="CLAS-02",
                                  name="Beta")
        resp = client.put(
            f"/classes/{other['id']}",
            json={"code": "CLAS-01"},
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_update_repoint_program_missing_anchor(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        resp = client.put(
            f"/classes/{body['id']}",
            json={"program_id": "prog-missing"},
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text

    def test_update_missing_is_not_found(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.put(
            "/classes/nope", json={"name": "X"}, headers=_auth(token)
        )
        assert resp.status_code == 404, resp.text

    def test_cross_tenant_update_is_forbidden(
        self, client, test_engine, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        _seed_anchors(test_engine, tenant_id=SCHOOL_B)
        _provision_user(
            test_engine, "adminb3@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "adminb3@example.com", "password1"),
            SCHOOL_B,
        )
        resp = client.put(
            f"/classes/{body['id']}",
            json={"name": "X"},
            headers=_auth(token_b),
        )
        assert resp.status_code == 403, resp.text


class TestDeactivateLifecycle:
    def test_deactivate_soft_terminal(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        resp = client.put(
            f"/classes/{body['id']}",
            json={"is_active": False},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["is_active"] is False
        # No row loss — the row remains readable (soft-terminal).
        get = client.get(f"/classes/{body['id']}", headers=_auth(token))
        assert get.status_code == 200
        assert get.json()["is_active"] is False

    def test_reactivate_restores(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        client.put(
            f"/classes/{body['id']}",
            json={"is_active": False},
            headers=_auth(token),
        )
        resp = client.put(
            f"/classes/{body['id']}",
            json={"is_active": True},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["is_active"] is True

    def test_inactive_to_inactive_is_bad_request(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        client.put(
            f"/classes/{body['id']}",
            json={"is_active": False},
            headers=_auth(token),
        )
        resp = client.put(
            f"/classes/{body['id']}",
            json={"is_active": False},
            headers=_auth(token),
        )
        # R-07: ACTIVE <-> INACTIVE only — no state machine.
        assert resp.status_code == 400, resp.text

    def test_deactivate_plus_field_edit_api(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        body = _create_class_api(client, token)
        resp = client.put(
            f"/classes/{body['id']}",
            json={"is_active": False, "description": "Retired batch"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["is_active"] is False
        assert resp.json()["description"] == "Retired batch"