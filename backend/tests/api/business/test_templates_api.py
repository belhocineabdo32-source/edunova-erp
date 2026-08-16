"""ADR-045 T1 — Templates API end-to-end tests (permission gates, lifecycle,
published-version immutability, tenant isolation, preview-never-issues)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.infrastructure.persistence.document_engine.template_tables import (
    template_definition_table,
    template_table,
    template_version_table,
)
from app.main import app
from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

TEMPLATE_PAYLOAD = {"code": "sample-doc", "name": "Sample Document"}

VERSION_CONTENT = {
    "body_html": "<html><body><h1>Sample Document</h1><p>{{ data.name }}</p></body></html>",
    "allowed_schema": {"name": {"type": "str", "required": True}},
    "bindings": {"who": "name"},
    "output_capabilities": ["html", "print"],
    "asset_refs": [],
    "localization_variants": {"en": {"direction": "ltr", "default": True}},
}

ADMIN_CODES = (
    "template.view", "template.create", "template.update",
    "template.publish", "template.retire",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_templates_api.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        template_table.create(conn, checkfirst=True)
        template_version_table.create(conn, checkfirst=True)
        template_definition_table.create(conn, checkfirst=True)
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
        for table in (template_definition_table, template_version_table, template_table):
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


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
    )
    token = _switch(
        client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
    )
    return client, token


class TestTemplatesAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/templates").status_code == 401
        assert client.post("/templates", json=TEMPLATE_PAYLOAD).status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/templates", headers=_auth(token)).status_code == 403

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "reader@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("template.view",),
        )
        token = _switch(
            client, _login(client, "reader@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 403

    def test_publish_requires_publish_permission(self, client, test_engine, admin_ctx):
        client, token = admin_ctx
        tid = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token)).json()["id"]
        client.post(f"/templates/{tid}/versions", json=VERSION_CONTENT, headers=_auth(token))
        _provision_user(
            test_engine, "updater@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("template.view", "template.update"),
        )
        ut = _switch(
            client, _login(client, "updater@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(f"/templates/{tid}/versions/1/publish", headers=_auth(ut))
        assert resp.status_code == 403


class TestTemplatesLifecycle:
    def _create_version(self, client, token, tid, **overrides):
        return client.post(
            f"/templates/{tid}/versions",
            json={**VERSION_CONTENT, **overrides},
            headers=_auth(token),
        )

    def test_create_get_update_template(self, admin_ctx):
        client, token = admin_ctx
        resp = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["code"] == "sample-doc"
        assert body["school_id"] == SCHOOL_A
        got = client.get(f"/templates/{body['id']}", headers=_auth(token))
        assert got.status_code == 200 and got.json()["name"] == "Sample Document"
        upd = client.put(
            f"/templates/{body['id']}",
            json={"name": "Renamed Sample", "is_active": False},
            headers=_auth(token),
        )
        assert upd.status_code == 200
        assert upd.json()["name"] == "Renamed Sample"
        assert upd.json()["is_active"] is False

    def test_duplicate_code_409(self, admin_ctx):
        client, token = admin_ctx
        client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token))
        resp = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token))
        assert resp.status_code == 409

    def test_version_lifecycle_draft_publish_retire(self, admin_ctx):
        client, token = admin_ctx
        tid = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token)).json()["id"]
        v = self._create_version(client, token, tid)
        assert v.status_code == 201, v.text
        vbody = v.json()
        assert vbody["status"] == "DRAFT"
        assert vbody["number"] == 1
        assert vbody["definition"]["body_html"].startswith("<html>")
        # publish
        pub = client.post(f"/templates/{tid}/versions/1/publish", headers=_auth(token))
        assert pub.status_code == 200, pub.text
        assert pub.json()["status"] == "PUBLISHED"
        # published version is immutable
        edit = client.put(
            f"/templates/{tid}/versions/1",
            json={"body_html": "<html><body>CHANGED</body></html>"},
            headers=_auth(token),
        )
        assert edit.status_code == 409, edit.text
        # retire
        ret = client.post(f"/templates/{tid}/versions/1/retire", headers=_auth(token))
        assert ret.status_code == 200
        assert ret.json()["status"] == "RETIRED"
        # substantive change creates a NEW version
        v2 = self._create_version(client, token, tid, body_html="<html><body>v2 {{ data.name }}</body></html>")
        assert v2.status_code == 201
        assert v2.json()["number"] == 2

    def test_publish_without_definition_rejected(self, admin_ctx):
        client, token = admin_ctx
        tid = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = client.post(f"/templates/{tid}/versions/1/publish", headers=_auth(token))
        assert resp.status_code == 404

    def test_invalid_binding_rejected(self, admin_ctx):
        client, token = admin_ctx
        tid = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token)).json()["id"]
        resp = self._create_version(client, token, tid, bindings={"x": "name.unknown"})
        assert resp.status_code == 400, resp.text

    def test_preview_renders_but_never_issues(self, admin_ctx):
        client, token = admin_ctx
        tid = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token)).json()["id"]
        self._create_version(client, token, tid)
        client.post(f"/templates/{tid}/versions/1/publish", headers=_auth(token))
        resp = client.post(
            f"/templates/{tid}/versions/1/preview",
            json={"locale": "en", "payload": {"name": "Preview Name"}},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert "Preview Name" in resp.text
        # Preview is rendering-only — there is no issuance/persistence path
        # in the T1 renderer (verified in test_t1_rendering.py::TestPreviewSemantics).

    def test_preview_invalid_payload_400(self, admin_ctx):
        client, token = admin_ctx
        tid = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token)).json()["id"]
        self._create_version(client, token, tid)
        resp = client.post(
            f"/templates/{tid}/versions/1/preview",
            json={"payload": {"name": 42}},
            headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_preview_ssti_blocked(self, admin_ctx):
        client, token = admin_ctx
        tid = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token)).json()["id"]
        self._create_version(client, token, tid, body_html="{{ data.__class__ }}")
        resp = client.post(
            f"/templates/{tid}/versions/1/preview",
            json={"payload": {"name": "X"}},
            headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_tenant_isolation(self, client, test_engine, admin_ctx):
        client, token_a = admin_ctx
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )
        tid = client.post("/templates", json=TEMPLATE_PAYLOAD, headers=_auth(token_a)).json()["id"]
        # tenant B cannot see tenant A's template
        assert client.get(f"/templates/{tid}", headers=_auth(token_b)).status_code == 403
        # tenant B's list is empty
        assert client.get("/templates", headers=_auth(token_b)).json() == []
        # tenant B cannot publish tenant A's version
        self._create_version(client, token_a, tid)
        resp = client.post(f"/templates/{tid}/versions/1/publish", headers=_auth(token_b))
        assert resp.status_code == 403
