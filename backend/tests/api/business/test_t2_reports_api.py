"""ADR-045 T2 — Reports + Operational Forms API tests (permission gates,
lifecycle, preview/pdf/excel, tenant isolation)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.infrastructure.persistence.document_engine.report_definition_table import (
    report_definition_table,
)
from app.main import app
from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

REPORT_PERMS = (
    "report.view", "report.create", "report.update",
    "report.generate", "report.export",
    "operational_form.view", "operational_form.create",
    "operational_form.update", "operational_form.generate",
    "template.view", "template.create", "template.update", "template.publish",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_t2_api.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    from app.infrastructure.persistence.document_engine.data_source_table import (
        data_source_table,
    )
    from app.infrastructure.persistence.document_engine.document_metadata_table import (
        document_metadata_table,
    )
    from app.infrastructure.persistence.document_engine.generation_request_table import (
        generation_request_table,
    )

    with engine.begin() as conn:
        document_metadata_table.create(conn, checkfirst=True)
        data_source_table.create(conn, checkfirst=True)
        generation_request_table.create(conn, checkfirst=True)
        report_definition_table.create(conn, checkfirst=True)
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture(autouse=True)
def _clean_tables(test_engine):
    from app.infrastructure.persistence.document_engine.data_source_table import (
        data_source_table,
    )
    from app.infrastructure.persistence.document_engine.document_metadata_table import (
        document_metadata_table,
    )
    from app.infrastructure.persistence.document_engine.generation_request_table import (
        generation_request_table,
    )

    with test_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
        for table in (report_definition_table, generation_request_table, data_source_table, document_metadata_table):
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


def _make_template_with_published_version(client, token, code="list") -> tuple[str, int]:
    tid = client.post("/templates", json={"code": code, "name": "List"}, headers=_auth(token)).json()["id"]
    client.post(
        f"/templates/{tid}/versions",
        json={
            "body_html": (
                "<html><body><h1>Sample Report</h1>"
                "{% for r in data.rows %}<p>{{ r.name }} — {{ r.code }}</p>{% endfor %}"
                "</body></html>"
            ),
            "allowed_schema": {
                "rows": {
                    "type": "list",
                    "items": {
                        "type": "dict",
                        "fields": {
                            "code": {"type": "str"},
                            "name": {"type": "str"},
                            "status": {"type": "str", "nullable": True},
                            "subject_code": {"type": "str", "nullable": True},
                            "program_code": {"type": "str", "nullable": True},
                            "level_code": {"type": "str", "nullable": True},
                            "min_capacity": {"type": "int", "nullable": True},
                            "max_capacity": {"type": "int", "nullable": True},
                        },
                    },
                }
            },
            "bindings": {},
            "output_capabilities": ["html", "print", "pdf"],
            "asset_refs": [],
            "localization_variants": {"en": {"direction": "ltr", "default": True}},
        },
        headers=_auth(token),
    )
    client.post(f"/templates/{tid}/versions/1/publish", headers=_auth(token))
    return tid, 1


def _seed_group(engine, tenant_id=SCHOOL_A) -> None:
    from app.models.group import Group

    with Session(engine) as session:
        session.add(
            Group(
                id="g-1", school_id=tenant_id, tenant_id=tenant_id, version=1,
                code="EN-M1", name="English M1",
                subject_id="s", program_id="p", level_id="l",
            )
        )
        session.commit()


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=REPORT_PERMS,
    )
    token = _switch(
        client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
    )
    return client, token


def _make_report(client, token, category="report") -> str:
    tid, version = _make_template_with_published_version(client, token, code="list")
    resp = client.post(
        f"/{category}s",
        json={
            "code": "group-list", "name": "Group List",
            "data_source_code": "academic.group_list",
            "template_id": tid, "template_version": version,
        },
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


class TestReportsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/reports").status_code == 401
        assert client.get("/operational-forms").status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/reports", headers=_auth(token)).status_code == 403
        assert client.get("/operational-forms", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine, admin_ctx):
        client, token = admin_ctx
        tid, version = _make_template_with_published_version(client, token, code="list")
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("report.view",),
        )
        rt = _switch(
            client, _login(client, "reader@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/reports",
            json={
                "code": "group-list", "name": "G",
                "data_source_code": "academic.group_list",
                "template_id": tid, "template_version": version,
            },
            headers=_auth(rt),
        )
        assert resp.status_code == 403

    def test_requires_generate_permission_for_pdf(self, client, test_engine, admin_ctx):
        client, token = admin_ctx
        definition_id = _make_report(client, token)
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("report.view",),
        )
        vt = _switch(
            client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            f"/reports/{definition_id}/pdf", json={}, headers=_auth(vt),
        )
        assert resp.status_code == 403


class TestReportsLifecycle:
    def test_create_get_list_update(self, admin_ctx):
        client, token = admin_ctx
        definition_id = _make_report(client, token)
        got = client.get(f"/reports/{definition_id}", headers=_auth(token))
        assert got.status_code == 200
        assert got.json()["category"] == "report"
        listing = client.get("/reports", headers=_auth(token))
        assert listing.status_code == 200
        assert len(listing.json()) == 1
        upd = client.put(
            f"/reports/{definition_id}",
            json={"name": "Group List v2", "is_active": False},
            headers=_auth(token),
        )
        assert upd.status_code == 200
        assert upd.json()["name"] == "Group List v2"

    def test_duplicate_code_409(self, admin_ctx):
        client, token = admin_ctx
        _make_report(client, token)
        tid, version = _make_template_with_published_version(client, token, code="list-2")
        resp = client.post(
            "/reports",
            json={
                "code": "group-list", "name": "Dup",
                "data_source_code": "academic.group_list",
                "template_id": tid, "template_version": version,
            },
            headers=_auth(token),
        )
        assert resp.status_code == 409

    def test_preview_html(self, admin_ctx, test_engine):
        client, token = admin_ctx
        _seed_group(test_engine, SCHOOL_A)
        definition_id = _make_report(client, token)
        resp = client.post(
            f"/reports/{definition_id}/preview",
            json={"parameters": {}}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert "Sample Report" in resp.text
        assert "EN-M1" in resp.text

    def test_preview_bad_parameter_400(self, admin_ctx):
        client, token = admin_ctx
        tid, version = _make_template_with_published_version(client, token, code="list")
        definition_id = client.post(
            "/reports",
            json={
                "code": "roster", "name": "Roster",
                "data_source_code": "enrollment.student_roster",
                "template_id": tid, "template_version": version,
            },
            headers=_auth(token),
        ).json()["id"]
        resp = client.post(
            f"/reports/{definition_id}/preview",
            json={"parameters": {}}, headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_excel_output(self, admin_ctx, test_engine):
        client, token = admin_ctx
        _seed_group(test_engine, SCHOOL_A)
        definition_id = _make_report(client, token)
        client.put(
            f"/reports/{definition_id}",
            json={"excel_schema": {
                "columns": [
                    {"header": "Code", "field": "code", "type": "str"},
                    {"header": "Name", "field": "name", "type": "str"},
                ]
            }},
            headers=_auth(token),
        )
        resp = client.post(
            f"/reports/{definition_id}/excel",
            json={"parameters": {}}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.headers["content-type"].startswith(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        assert resp.content[:2] == b"PK"

    def test_operational_form_distinct_surface(self, admin_ctx):
        client, token = admin_ctx
        tid, version = _make_template_with_published_version(client, token, code="list")
        resp = client.post(
            "/operational-forms",
            json={
                "code": "attendance-sheet", "name": "Attendance Sheet",
                "data_source_code": "academic.group_list",
                "template_id": tid, "template_version": version,
            },
            headers=_auth(token),
        )
        assert resp.status_code == 201
        assert resp.json()["category"] == "operational_form"
        # reports list does NOT contain the operational form
        assert len(client.get("/reports", headers=_auth(token)).json()) == 0
        assert len(client.get("/operational-forms", headers=_auth(token)).json()) == 1

    def test_tenant_isolation(self, client, test_engine, admin_ctx):
        client, token_a = admin_ctx
        definition_id = _make_report(client, token_a)
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=REPORT_PERMS,
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )
        assert client.get(f"/reports/{definition_id}", headers=_auth(token_b)).status_code == 403
        assert client.get("/reports", headers=_auth(token_b)).json() == []
        resp = client.post(
            f"/reports/{definition_id}/preview", json={}, headers=_auth(token_b),
        )
        assert resp.status_code == 403
