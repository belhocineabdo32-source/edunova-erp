"""ADR-045 T4 — Certificates API tests: permission gates (issuer vs
template manager — Q4), eligibility, issue lifecycle, revoke, reissue,
numbering, tenant isolation/IDOR, download, duplicate prevention."""

from __future__ import annotations

import uuid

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

PERMS = (
    "certificate.view", "certificate.issue", "certificate.revoke",
    "certificate.reissue", "certificate.download",
    "template.view", "template.create", "template.update", "template.publish",
)

CERT_BODY = (
    "<html><body><h1>Certificate</h1>"
    "<p>{{ data.student_name }}</p><p>{{ data.level_name }}</p>"
    "{% if data.certificate_number %}<p>{{ data.certificate_number }}</p>{% endif %}"
    "</body></html>"
)
CERT_SCHEMA = {
    "certificate_number": {"type": "str", "nullable": True},
    "achievement_context_type": {"type": "str"},
    "context_ref": {"type": "str"},
    "student_name": {"type": "str", "nullable": True},
    "student_code": {"type": "str", "nullable": True},
    "level_code": {"type": "str", "nullable": True},
    "level_name": {"type": "str", "nullable": True},
    "issued_at": {"type": "datetime"},
}
LEVEL_POLICY = [
    {"type": "enrollment_status", "statuses": ["completed", "graduated", "promoted"]},
    {"type": "level_eligible"},
    {"type": "administrative_approval"},
]
NON_LEVEL_POLICY = [{"type": "administrative_approval"}]


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_t4_api.db"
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


def _seed_academic(engine, tenant_id=SCHOOL_A) -> None:
    from app.models.curriculum import Curriculum
    from app.models.enrollment import Enrollment
    from app.models.level import Level
    from app.models.program import Program
    from app.models.school import School
    from app.models.student import Student

    with Session(engine) as session:
        if session.get(School, tenant_id) is None:
            session.add(
                School(
                    id=tenant_id, name="S", code=f"SCH-{tenant_id[-1]}",
                    email=f"{tenant_id}@x.com", language="en", timezone="UTC",
                    currency="DZD", subscription_plan="FREE", is_active=True,
                )
            )
        if session.query(Program).filter(Program.id == "prog-1").first() is None:
            session.add(
                Program(
                    id="prog-1", school_id=tenant_id, tenant_id=tenant_id, version=1,
                    code="P1", name="Program 1",
                )
            )
        if session.query(Curriculum).filter(Curriculum.id == "cur-1").first() is None:
            session.add(
                Curriculum(
                    id="cur-1", school_id=tenant_id, tenant_id=tenant_id, version=1,
                    program_id="prog-1", code="C1", name="Curriculum 1",
                )
            )
        if session.query(Level).filter(Level.id == "lvl-1").first() is None:
            session.add(
                Level(
                    id="lvl-1", school_id=tenant_id, tenant_id=tenant_id, version=1,
                    curriculum_id="cur-1", code="L1", name="Level 1",
                )
            )
        if session.query(Student).filter(Student.id == "stu-a").first() is None:
            session.add(
                Student(
                    id="stu-a", school_id=tenant_id, student_code="STU-A",
                    first_name="Ann", last_name="Applicant", gender="FEMALE",
                )
            )
        if session.query(Enrollment).filter(Enrollment.id == f"enr-{tenant_id[-1]}").first() is None:
            session.add(
                Enrollment(
                    id=f"enr-{tenant_id[-1]}", school_id=tenant_id, tenant_id=tenant_id, version=1,
                    student_id="stu-a", subject_id="s", program_id="p", level_id="lvl-1",
                    level_code="L1", level_name="Level 1", status="COMPLETED",
                )
            )
        session.commit()


def _make_template(client, token, body=CERT_BODY, code=None) -> str:
    if code is None:
        code = f"certificate-{uuid.uuid4().hex[:8]}"
    tid = client.post(
        "/templates", json={"code": code, "name": "Certificate"}, headers=_auth(token),
    ).json()["id"]
    client.post(
        f"/templates/{tid}/versions",
        json={
            "body_html": body,
            "allowed_schema": CERT_SCHEMA,
            "bindings": {},
            "output_capabilities": ["html"],
            "asset_refs": [],
            "localization_variants": {"en": {"direction": "ltr", "default": True}},
        },
        headers=_auth(token),
    )
    client.post(f"/templates/{tid}/versions/1/publish", headers=_auth(token))
    return tid


def _setup(client, token, test_engine, numbering=False, prefix="CERT-", policy=LEVEL_POLICY) -> str:
    _seed_academic(test_engine)
    template_id = _make_template(client, token)
    policy_code = f"policy-{uuid.uuid4().hex[:8]}"
    policy_resp = client.post(
        "/certificates/policies",
        json={"code": policy_code, "name": "Level Completion", "criteria": policy},
        headers=_auth(token),
    )
    assert policy_resp.status_code == 201, policy_resp.text
    policy_id = policy_resp.json()["id"]
    cfg = client.put(
        "/certificates/config",
        json={
            "template_id": template_id, "template_version": 1,
            "numbering_enabled": numbering, "numbering_prefix": prefix,
            "eligible_level_ids": ["lvl-1"],
            "active_policy_id": policy_id,
        },
        headers=_auth(token),
    )
    assert cfg.status_code == 200, cfg.text
    return template_id


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=PERMS,
    )
    token = _switch(
        client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
    )
    return client, token, test_engine


class TestCertificatesAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/certificates").status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/certificates", headers=_auth(token)).status_code == 403

    def test_template_manager_cannot_issue(self, client, test_engine, admin_ctx):
        """Q4: template.update != certificate.issue — Template Managers do
        NOT automatically receive issuer capability."""
        client, token, test_engine = admin_ctx
        _setup(client, token, test_engine)
        _provision_user(
            test_engine, "tpl-mgr@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("template.view", "template.create", "template.update", "template.publish"),
        )
        tm = _switch(
            client, _login(client, "tpl-mgr@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/certificates", headers=_auth(tm)).status_code == 403
        assert client.post(
            "/certificates/eligibility",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": True},
            headers=_auth(tm),
        ).status_code == 403
        assert client.post(
            "/certificates/issue",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": True},
            headers=_auth(tm),
        ).status_code == 403

    def test_revoke_and_reissue_need_own_permissions(self, client, test_engine, admin_ctx):
        client, token, test_engine = admin_ctx
        _setup(client, token, test_engine)
        cert = client.post(
            "/certificates/issue",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": True},
            headers=_auth(token),
        ).json()
        client.post(f"/certificates/{cert['id']}/issue", headers=_auth(token))
        _provision_user(
            test_engine, "issuer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("certificate.view", "certificate.issue"),
        )
        issuer = _switch(
            client, _login(client, "issuer@example.com", "password1"), SCHOOL_A,
        )
        # can view/issue but NOT revoke/reissue/download
        assert client.post(f"/certificates/{cert['id']}/revoke", headers=_auth(issuer)).status_code == 403
        assert client.post(f"/certificates/{cert['id']}/reissue", headers=_auth(issuer)).status_code == 403
        assert client.get(f"/certificates/{cert['id']}/download", headers=_auth(issuer)).status_code == 403


class TestCertificatesLifecycle:
    def test_eligibility_then_issue_list_download(self, admin_ctx):
        client, token, test_engine = admin_ctx
        _setup(client, token, test_engine)
        eligibility = client.post(
            "/certificates/eligibility",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": True},
            headers=_auth(token),
        )
        assert eligibility.status_code == 200
        assert eligibility.json()["eligible"] is True

        ineligible = client.post(
            "/certificates/eligibility",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": False},
            headers=_auth(token),
        )
        assert ineligible.json()["eligible"] is False

        draft = client.post(
            "/certificates/issue",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": True},
            headers=_auth(token),
        )
        assert draft.status_code == 201, draft.text
        body = draft.json()
        assert body["lifecycle"] == "DRAFT"
        assert body["achievement_context_type"] == "LEVEL_COMPLETION"
        # draft cannot be downloaded
        assert client.get(f"/certificates/{body['id']}/download", headers=_auth(token)).status_code == 409
        # issue transition
        issued = client.post(f"/certificates/{body['id']}/issue", headers=_auth(token))
        assert issued.status_code == 200
        assert issued.json()["lifecycle"] == "ISSUED"
        assert issued.json()["issued_by"] is not None
        # download works now and renders the certificate
        dl = client.get(f"/certificates/{body['id']}/download", headers=_auth(token))
        assert dl.status_code == 200
        assert "Ann Applicant" in dl.text
        # listing
        listing = client.get("/certificates", headers=_auth(token))
        assert listing.status_code == 200 and len(listing.json()) == 1

    def test_issue_ineligible_rejected(self, admin_ctx):
        client, token, test_engine = admin_ctx
        _setup(client, token, test_engine)
        resp = client.post(
            "/certificates/issue",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": False},
            headers=_auth(token),
        )
        assert resp.status_code == 422

    def test_revoke_and_reissue(self, admin_ctx):
        client, token, test_engine = admin_ctx
        _setup(client, token, test_engine)
        cert = client.post(
            "/certificates/issue",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": True},
            headers=_auth(token),
        ).json()
        client.post(f"/certificates/{cert['id']}/issue", headers=_auth(token))
        revoked = client.post(f"/certificates/{cert['id']}/revoke", headers=_auth(token))
        assert revoked.status_code == 200
        assert revoked.json()["lifecycle"] == "REVOKED"
        replacement = client.post(f"/certificates/{cert['id']}/reissue", headers=_auth(token))
        assert replacement.status_code == 200, replacement.text
        new_id = replacement.json()["id"]
        assert new_id != cert["id"]
        assert replacement.json()["reissued_from_id"] == cert["id"]
        # original remains preserved and downloadable
        original = client.get(f"/certificates/{cert['id']}", headers=_auth(token))
        assert original.status_code == 200
        assert original.json()["lifecycle"] == "REVOKED"
        assert client.get(f"/certificates/{cert['id']}/download", headers=_auth(token)).status_code == 200
        # a second reissue of the same original is rejected
        again = client.post(f"/certificates/{cert['id']}/reissue", headers=_auth(token))
        assert again.status_code == 409

    def test_course_workshop_training_independent_of_level(self, admin_ctx):
        """Q7: course/workshop/training certificates never require a Level."""
        client, token, test_engine = admin_ctx
        _setup(client, token, test_engine, policy=NON_LEVEL_POLICY)
        for context in ("COURSE_COMPLETION", "WORKSHOP_COMPLETION", "TRAINING_COMPLETION"):
            resp = client.post(
                "/certificates/issue",
                json={"achievement_context_type": context, "context_ref": f"ref-{context.lower()}", "student_id": None, "administrative_approval": True},
                headers=_auth(token),
            )
            assert resp.status_code == 201, resp.text
            assert resp.json()["context_ref"] == f"ref-{context.lower()}"
            client.post(f"/certificates/{resp.json()['id']}/issue", headers=_auth(token))

    def test_numbering_optionality(self, admin_ctx):
        client, token, test_engine = admin_ctx
        # disabled (course context → administrative-approval policy)
        _setup(client, token, test_engine, numbering=False, policy=NON_LEVEL_POLICY)
        resp = client.post(
            "/certificates/issue",
            json={"achievement_context_type": "COURSE_COMPLETION", "context_ref": "d-1", "student_id": None, "administrative_approval": True},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        no_number = resp.json()
        assert no_number["certificate_number"] is None
        # enabled — controlled sequence
        _setup(client, token, test_engine, numbering=True, prefix="CERT-", policy=NON_LEVEL_POLICY)
        n1 = client.post(
            "/certificates/issue",
            json={"achievement_context_type": "COURSE_COMPLETION", "context_ref": "e-1", "student_id": None, "administrative_approval": True},
            headers=_auth(token),
        ).json()
        assert n1["certificate_number"] == "CERT-000001"
        n2 = client.post(
            "/certificates/issue",
            json={"achievement_context_type": "WORKSHOP_COMPLETION", "context_ref": "e-2", "student_id": None, "administrative_approval": True},
            headers=_auth(token),
        ).json()
        assert n2["certificate_number"] == "CERT-000002"

    def test_duplicate_identity_blocked(self, admin_ctx):
        client, token, test_engine = admin_ctx
        _setup(client, token, test_engine, policy=NON_LEVEL_POLICY)
        payload = {
            "achievement_context_type": "COURSE_COMPLETION", "context_ref": "c-1",
            "student_id": None, "administrative_approval": True,
        }
        first = client.post("/certificates/issue", json={**payload, "idempotency_key": "k-1"}, headers=_auth(token))
        assert first.status_code == 201
        # same identity, NEW operation (different key) → conflict — never two
        second = client.post("/certificates/issue", json={**payload, "idempotency_key": "k-2"}, headers=_auth(token))
        assert second.status_code == 409
        # same identity, SAME operation (same key) → deterministic safe result
        same = client.post("/certificates/issue", json={**payload, "idempotency_key": "k-1"}, headers=_auth(token))
        assert same.status_code == 201
        assert same.json()["id"] == first.json()["id"]

    def test_tenant_isolation_idor(self, client, test_engine, admin_ctx):
        client, token_a, test_engine = admin_ctx
        _setup(client, token_a, test_engine)
        cert = client.post(
            "/certificates/issue",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": True},
            headers=_auth(token_a),
        ).json()
        client.post(f"/certificates/{cert['id']}/issue", headers=_auth(token_a))
        # tenant B: same permissions, different tenant
        _provision_user(
            test_engine, "b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=PERMS,
        )
        token_b = _switch(
            client, _login(client, "b@example.com", "password1"), SCHOOL_B,
        )
        assert client.get(f"/certificates/{cert['id']}", headers=_auth(token_b)).status_code == 403
        assert client.post(
            f"/certificates/{cert['id']}/issue", headers=_auth(token_b),
        ).status_code == 403
        assert client.post(
            f"/certificates/{cert['id']}/revoke", headers=_auth(token_b),
        ).status_code == 403
        assert client.post(
            f"/certificates/{cert['id']}/reissue", headers=_auth(token_b),
        ).status_code == 403
        assert client.get(
            f"/certificates/{cert['id']}/download", headers=_auth(token_b),
        ).status_code == 403
        # tenant B cannot evaluate tenant A eligibility either
        assert client.post(
            "/certificates/eligibility",
            json={"achievement_context_type": "LEVEL_COMPLETION", "context_ref": "lvl-1", "student_id": "stu-a", "administrative_approval": True},
            headers=_auth(token_b),
        ).status_code == 400  # config not set in B

    def test_policy_schema_validation_api(self, admin_ctx):
        client, token, test_engine = admin_ctx
        resp = client.post(
            "/certificates/policies",
            json={"code": "bad", "name": "Bad", "criteria": [{"type": "attendance_percentage", "min": 80}]},
            headers=_auth(token),
        )
        assert resp.status_code == 400
