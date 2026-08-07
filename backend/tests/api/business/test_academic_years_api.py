"""BCMP-011 (Academic Years BC) — academic years API end-to-end tests
(ADR-038 §4/§5/§6/§9/§10).

Covers: authorization gates (academic_years.view/create/update — NO
``academic_years.delete`` permission; the DELETE verb is not routed ->
405, ADR-038 R-1), the 4-endpoint surface (list/create/get/update),
the name-uniqueness invariant (409 — R-2 dual enforcement), the
date-overlap invariant (409), the close-guard (a year referenced by
ANY tenant-scoped Class row cannot be closed -> 409; delete is replaced
by guarded close, ADR-038 R-1/R-3), the ACTIVE <-> INACTIVE lifecycle
(inactive->inactive transitions -> 400 — no status machine, ADR-038
§5), reactivation (unrestrained), the current-switch single rule
(R-7: PUT is_current=true switches + auto-closes the previous current;
is_current=false clears the flag only), tenant isolation (ownership
probe -> 403), the schema boundary (school_id mirror; no version
exposed; extra fields -> 422; status PG name-tokens verbatim — R-8),
and the legacy F3 path shape (``/academic-years/`` trailing-slash
redirect stays as the frozen auth tests expect).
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

ADMIN_CODES = (
    "academic_years.view",
    "academic_years.create",
    "academic_years.update",
)
VIEWER_CODES = ("academic_years.view",)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_academic_years_api.db"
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
    # The legacy ORM ``academic_years`` table exists WITHOUT the
    # additive columns (the frozen ORM model is untouched by BCMP-011);
    # apply the additive migration shape (ADR-038 §8 — R-5) exactly as
    # the live migration f6b1a2c3d4e5 does. The unique
    # ``uq_school_academic_year`` pre-exists in the legacy model
    # (R-2).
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
    # The legacy ``classes`` consumer table (ADR-038 R-3 close-guard
    # probe — ANY tenant-scoped Class row referencing the year).
    assert "classes" in Base.metadata.tables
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


def _seed_class(engine, class_id="cls-a", tenant_id=SCHOOL_A,
                academic_year_id="year-x") -> None:
    session = Session(engine)
    try:
        session.execute(
            text(
                "INSERT INTO classes (id, school_id, program_id, "
                "academic_year_id, code, name, capacity, display_order, "
                "is_active, created_at, updated_at) VALUES (:cid, :tenant, "
                "'prog-1', :yid, 'CLS-A', 'Class A', 30, 1, 1, "
                "'2026-01-01', '2026-01-01')"
            ),
            {"cid": class_id, "tenant": tenant_id, "yid": academic_year_id},
        )
        session.commit()
    finally:
        session.close()


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password123",
        tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
    )
    token = _switch(
        client,
        _login(client, "admin@example.com", "password123"),
        SCHOOL_A,
    )
    return client, token, test_engine


def _create_payload(**overrides) -> dict:
    payload = {
        "name": "2025-2026",
        "start_date": "2025-09-01",
        "end_date": "2026-06-30",
        "is_current": False,
    }
    payload.update(overrides)
    return payload


def _create_year_api(client, token, **overrides) -> dict:
    resp = client.post(
        "/academic-years",
        json=_create_payload(**overrides),
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestAuthorization:
    def test_academic_years_require_authentication(self, client) -> None:
        resp = client.get("/academic-years")
        assert resp.status_code == 401, resp.text

    def test_list_requires_view_permission(self, client, test_engine) -> None:
        _provision_user(
            test_engine, "noview@example.com", "password123",
            tenant_id=SCHOOL_A,
            permission_codes=("attendance.view",),
        )
        token = _switch(
            client,
            _login(client, "noview@example.com", "password123"),
            SCHOOL_A,
        )
        resp = client.get("/academic-years", headers=_auth(token))
        assert resp.status_code == 403

    def test_create_requires_create_permission(self, client, test_engine) -> None:
        _provision_user(
            test_engine, "viewonly@example.com", "password123",
            tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
        )
        token = _switch(
            client,
            _login(client, "viewonly@example.com", "password123"),
            SCHOOL_A,
        )
        resp = client.post(
            "/academic-years",
            json=_create_payload(),
            headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_update_requires_update_permission(self, client, admin_ctx) -> None:
        client, token, engine = admin_ctx
        year = _create_year_api(client, token)
        _provision_user(
            engine, "viewonly2@example.com", "password123",
            tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
        )
        viewer = _switch(
            client,
            _login(client, "viewonly2@example.com", "password123"),
            SCHOOL_A,
        )
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"name": "Changed"},
            headers=_auth(viewer),
        )
        assert resp.status_code == 403

    def test_delete_is_not_routed(self, client, admin_ctx) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token)
        resp = client.delete(
            f"/academic-years/{year['id']}", headers=_auth(token)
        )
        assert resp.status_code == 405

    def test_no_delete_permission_code_in_seed(self) -> None:
        import scripts.seed_identity_roles as seed_mod

        code = "academic_years.delete"
        assert all(
            code not in role.get("permissions", [])
            for role in seed_mod.BASELINE_ROLES
        )


class TestCrud:
    def test_create_happy_path(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_year_api(client, token)
        assert body["name"] == "2025-2026"
        assert body["status"] == "PLANNED"
        assert body["is_current"] is False
        assert body["school_id"] == SCHOOL_A  # tenant mirror (ADR-027)
        assert "tenant_id" not in body  # server-written only
        assert "version" not in body  # P4 — never exposed

    def test_create_as_current_lands_active(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        body = _create_year_api(client, token, is_current=True)
        assert body["status"] == "ACTIVE"
        assert body["is_current"] is True

    def test_create_unknown_field_rejected(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/academic-years",
            json={**_create_payload(), "tenant_id": SCHOOL_B},
            headers=_auth(token),
        )
        assert resp.status_code == 422

    def test_list(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_year_api(client, token, name="2024-2025",
                         start_date="2024-09-01", end_date="2025-06-30")
        _create_year_api(client, token)
        resp = client.get("/academic-years", headers=_auth(token))
        assert resp.status_code == 200
        names = [y["name"] for y in resp.json()]
        assert names == ["2025-2026", "2024-2025"]  # start_date desc

    def test_get(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token)
        resp = client.get(
            f"/academic-years/{year['id']}", headers=_auth(token)
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "2025-2026"

    def test_get_missing_is_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.get(
            "/academic-years/year-missing", headers=_auth(token)
        )
        assert resp.status_code == 404

    def test_update_field_edit(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token)
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"name": "2025-2026 v2"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "2025-2026 v2"

    def test_legacy_trailing_slash_redirect_shape(self, admin_ctx) -> None:
        # The frozen F3 auth rows hit ``/academic-years/`` — the
        # trailing-slash redirect must keep working unchanged (paths
        # unchanged; only the DELETE method was removed).
        client, token, _ = admin_ctx
        resp = client.get("/academic-years/", headers=_auth(token))
        assert resp.status_code in (200, 307)


class TestInvariants:
    def test_duplicate_name_conflict(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_year_api(client, token)
        resp = client.post(
            "/academic-years",
            json=_create_payload(name="2025-2026"),
            headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_same_name_other_tenant_allowed(self, admin_ctx,
                                            test_engine) -> None:
        client, token, _ = admin_ctx
        _create_year_api(client, token, name="2025-2026")
        _provision_user(
            test_engine, "admin2@example.com", "password123",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "admin2@example.com", "password123"),
            SCHOOL_B,
        )
        resp = client.post(
            "/academic-years",
            json=_create_payload(name="2025-2026"),
            headers=_auth(token_b),
        )
        assert resp.status_code == 201

    def test_overlap_conflict(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_year_api(client, token)
        resp = client.post(
            "/academic-years",
            json=_create_payload(
                name="2026-2027",
                start_date="2026-06-01",
                end_date="2027-06-30",
            ),
            headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_invalid_dates_validation(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/academic-years",
            json=_create_payload(
                start_date="2027-09-01",
                end_date="2026-06-30",
            ),
            headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_update_duplicate_name_conflict(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _create_year_api(client, token, name="2024-2025",
                         start_date="2024-09-01", end_date="2025-06-30")
        year = _create_year_api(client, token)
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"name": "2024-2025"},
            headers=_auth(token),
        )
        assert resp.status_code == 409


class TestLifecycle:
    def test_close_active_year(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token, is_current=True)
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"status": "CLOSED"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "CLOSED"

    def test_close_guarded_while_class_references(self, admin_ctx,
                                                  test_engine) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token, is_current=True)
        _seed_class(test_engine, academic_year_id=year["id"])
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"status": "CLOSED"},
            headers=_auth(token),
        )
        assert resp.status_code == 409
        # Identity handler restyles HTTPException bodies to
        # code/message.
        assert "class" in resp.json()["message"].lower()
        # Row stays ACTIVE.
        get = client.get(
            f"/academic-years/{year['id']}", headers=_auth(token)
        )
        assert get.json()["status"] == "ACTIVE"

    def test_other_tenant_class_reference_does_not_block(
        self, admin_ctx, test_engine
    ) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token, is_current=True)
        _seed_class(test_engine, class_id="cls-b", tenant_id=SCHOOL_B,
                    academic_year_id=year["id"])
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"status": "CLOSED"},
            headers=_auth(token),
        )
        assert resp.status_code == 200

    def test_reactivate_unrestrained_even_when_referenced(
        self, admin_ctx, test_engine
    ) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token, is_current=True)
        # Close while unreferenced (clean close -> CLOSED).
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"status": "CLOSED"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        # Now a class row references the year — the guard would block a
        # NEW close, but reactivation is unrestrained (ADR-038 §5).
        _seed_class(test_engine, academic_year_id=year["id"])
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"status": "ACTIVE"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "ACTIVE"
        # And the guard is live again: closing the referenced year is
        # blocked.
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"status": "CLOSED"},
            headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_inactive_to_inactive_rejected(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token, is_current=True)
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"status": "CLOSED"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"status": "ARCHIVED"},
            headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_archive_is_soft_terminal(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token, is_current=True)
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"status": "ARCHIVED"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "ARCHIVED"


class TestCurrentSwitchRule:
    def test_switch_current_demotes_previous(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        old = _create_year_api(client, token, is_current=True)
        new = _create_year_api(client, token, name="2024-2025",
                               start_date="2024-09-01",
                               end_date="2025-06-30")
        resp = client.put(
            f"/academic-years/{new['id']}",
            json={"is_current": True},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "ACTIVE"
        assert resp.json()["is_current"] is True
        old_get = client.get(
            f"/academic-years/{old['id']}", headers=_auth(token)
        )
        assert old_get.json()["status"] == "CLOSED"
        assert old_get.json()["is_current"] is False

    def test_clear_current_flag_only(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token, is_current=True)
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"is_current": False},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["is_current"] is False
        assert resp.json()["status"] == "ACTIVE"  # flag only — no close


class TestTenantIsolation:
    def test_cross_tenant_get_is_403(self, admin_ctx, test_engine) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token)
        _provision_user(
            test_engine, "admin2@example.com", "password123",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "admin2@example.com", "password123"),
            SCHOOL_B,
        )
        resp = client.get(
            f"/academic-years/{year['id']}", headers=_auth(token_b)
        )
        assert resp.status_code == 403

    def test_cross_tenant_update_is_403(self, admin_ctx,
                                        test_engine) -> None:
        client, token, _ = admin_ctx
        year = _create_year_api(client, token)
        _provision_user(
            test_engine, "admin3@example.com", "password123",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "admin3@example.com", "password123"),
            SCHOOL_B,
        )
        resp = client.put(
            f"/academic-years/{year['id']}",
            json={"name": "stolen"},
            headers=_auth(token_b),
        )
        assert resp.status_code == 403
        # Row unchanged.
        get = client.get(
            f"/academic-years/{year['id']}", headers=_auth(token)
        )
        assert get.json()["name"] == "2025-2026"

    def test_list_is_tenant_scoped(self, admin_ctx, test_engine) -> None:
        client, token, _ = admin_ctx
        _create_year_api(client, token, name="2025-2026")
        _provision_user(
            test_engine, "admin4@example.com", "password123",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "admin4@example.com", "password123"),
            SCHOOL_B,
        )
        _create_year_api(client, token_b, name="2030-2031")
        resp_a = client.get("/academic-years", headers=_auth(token))
        resp_b = client.get("/academic-years", headers=_auth(token_b))
        assert [y["name"] for y in resp_a.json()] == ["2025-2026"]
        assert [y["name"] for y in resp_b.json()] == ["2030-2031"]