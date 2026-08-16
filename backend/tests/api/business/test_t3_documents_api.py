"""ADR-045 T3 — Official Documents API tests (permission gates, generate/
finalize/snapshot/download, IDOR, tenant isolation)."""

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

DOC_PERMS = (
    "document.view", "document.generate", "document.download",
    "template.view", "template.create", "template.update", "template.publish",
)

BODY_V1 = "<html><body><h1>Sample Document V1</h1><p>{{ data.name }}</p></body></html>"


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_t3_api.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})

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


def _make_template(client, token, body=BODY_V1, code="tpl") -> tuple[str, int]:
    tid = client.post("/templates", json={"code": code, "name": "T"}, headers=_auth(token)).json()["id"]
    client.post(
        f"/templates/{tid}/versions",
        json={
            "body_html": body,
            "allowed_schema": {"name": {"type": "str", "required": True}},
            "bindings": {},
            "output_capabilities": ["html"],
            "asset_refs": [],
            "localization_variants": {"en": {"direction": "ltr", "default": True}},
        },
        headers=_auth(token),
    )
    client.post(f"/templates/{tid}/versions/1/publish", headers=_auth(token))
    return tid, 1


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=DOC_PERMS,
    )
    token = _switch(
        client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
    )
    return client, token


def _generate(client, token, template_id, version=1, key="gen-1", params=None) -> dict:
    resp = client.post(
        "/documents/generate",
        json={
            "template_id": template_id,
            "template_version": version,
            "parameters": params or {"name": "Sample Name"},
            "idempotency_key": key,
        },
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestDocumentsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/documents").status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/documents", headers=_auth(token)).status_code == 403

    def test_requires_generate_permission(self, client, test_engine, admin_ctx):
        client, token = admin_ctx
        template_id, version = _make_template(client, token)
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("document.view",),
        )
        vt = _switch(
            client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/documents/generate",
            json={
                "template_id": template_id, "template_version": version,
                "idempotency_key": "k-1",
            },
            headers=_auth(vt),
        )
        assert resp.status_code == 403

    def test_requires_download_permission(self, client, test_engine, admin_ctx):
        client, token = admin_ctx
        template_id, version = _make_template(client, token)
        doc = _generate(client, token, template_id, version)
        _provision_user(
            test_engine, "viewer3@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("document.view",),
        )
        vt = _switch(
            client, _login(client, "viewer3@example.com", "password1"), SCHOOL_A,
        )
        resp = client.get(f"/documents/{doc['id']}/download", headers=_auth(vt))
        assert resp.status_code == 403


class TestDocumentsLifecycle:
    def test_generate_snapshot_finalize_download(self, admin_ctx):
        client, token = admin_ctx
        template_id, version = _make_template(client, token)
        doc = _generate(client, token, template_id, version)
        assert doc["lifecycle"] == "GENERATED"
        assert doc["mime"] == "text/html"
        assert len(doc["sha256"]) == 64
        # snapshot
        snap = client.get(f"/documents/{doc['id']}/snapshot", headers=_auth(token))
        assert snap.status_code == 200
        body = snap.json()
        assert body["template_version"] == 1
        assert "Sample Document V1" in body["template_definition"]
        # finalize
        fin = client.post(f"/documents/{doc['id']}/finalize", headers=_auth(token))
        assert fin.status_code == 200
        assert fin.json()["lifecycle"] == "FINAL"
        # finalize again → 400
        again = client.post(f"/documents/{doc['id']}/finalize", headers=_auth(token))
        assert again.status_code == 400
        # download with integrity
        dl = client.get(f"/documents/{doc['id']}/download", headers=_auth(token))
        assert dl.status_code == 200
        assert dl.headers["content-type"].startswith("text/html")
        assert "Sample Document V1" in dl.text
        # list
        listing = client.get("/documents", headers=_auth(token))
        assert listing.status_code == 200
        assert len(listing.json()) == 1

    def test_idempotent_generation(self, admin_ctx):
        client, token = admin_ctx
        template_id, version = _make_template(client, token)
        doc_a = _generate(client, token, template_id, version, key="gen-1")
        doc_b = _generate(client, token, template_id, version, key="gen-1")
        assert doc_a["id"] == doc_b["id"]
        listing = client.get("/documents", headers=_auth(token)).json()
        assert len(listing) == 1

    def test_unknown_document_404(self, admin_ctx):
        client, token = admin_ctx
        assert client.get("/documents/nope", headers=_auth(token)).status_code == 404

    def test_tenant_isolation_idor(self, client, test_engine, admin_ctx):
        client, token_a = admin_ctx
        template_id, version = _make_template(client, token_a)
        doc = _generate(client, token_a, template_id, version)
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=DOC_PERMS,
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )
        # IDOR: tenant B cannot read/download/finalize tenant A's document
        assert client.get(f"/documents/{doc['id']}", headers=_auth(token_b)).status_code == 403
        assert client.get(f"/documents/{doc['id']}/download", headers=_auth(token_b)).status_code == 403
        assert client.get(f"/documents/{doc['id']}/snapshot", headers=_auth(token_b)).status_code == 403
        assert client.post(f"/documents/{doc['id']}/finalize", headers=_auth(token_b)).status_code == 403
        # tenant B's list is empty
        assert client.get("/documents", headers=_auth(token_b)).json() == []
