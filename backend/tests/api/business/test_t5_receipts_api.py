"""ADR-045 T5 — Payment Receipts API tests (permission gates, generate/
config/download, IDOR/tenant isolation, idempotency, numbering)."""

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

PERMS = (
    "receipt.view", "receipt.generate", "receipt.download",
    "template.view", "template.create", "template.update", "template.publish",
)

RECEIPT_BODY = (
    "<html><body><h1>Payment Receipt</h1>"
    "<p>{{ data.student_name }}</p><p>{{ data.amount }}</p>"
    "{% if data.receipt_number %}<p>{{ data.receipt_number }}</p>{% endif %}"
    "</body></html>"
)
RECEIPT_SCHEMA = {
    "payment_id": {"type": "str"},
    "invoice_id": {"type": "str"},
    "invoice_number": {"type": "str", "nullable": True},
    "invoice_status": {"type": "str", "nullable": True},
    "amount": {"type": "decimal"},
    "method": {"type": "str"},
    "reference": {"type": "str", "nullable": True},
    "paid_at": {"type": "datetime"},
    "currency": {"type": "str", "nullable": True},
    "contract_id": {"type": "str", "nullable": True},
    "enrollment_id": {"type": "str", "nullable": True},
    "student_name": {"type": "str", "nullable": True},
    "receipt_number": {"type": "str", "nullable": True},
}


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_t5_api.db"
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


def _seed_finance(engine, tenant_id=SCHOOL_A, payment_id="pay-1") -> None:
    from datetime import date, datetime

    from app.models.billing import FinancialContract, Invoice, Payment
    from app.models.enrollment import Enrollment
    from app.models.school import School
    from app.models.student import Student

    with Session(engine) as session:
        session.add_all([
            School(
                id=tenant_id, name="S", code=f"SCH-{tenant_id[-1]}",
                email=f"{tenant_id}@x.com", language="en", timezone="UTC",
                currency="DZD", subscription_plan="FREE", is_active=True,
            ),
            Student(
                id="stu-1", school_id=tenant_id, student_code="STU-1",
                first_name="Ann", last_name="Applicant", gender="FEMALE",
            ),
            Enrollment(
                id="enr-1", school_id=tenant_id, tenant_id=tenant_id, version=1,
                student_id="stu-1", subject_id="s", program_id="p", level_id="l",
                level_code="L1", level_name="Level 1", status="ACTIVE",
            ),
            FinancialContract(
                id="ctr-1", school_id=tenant_id, tenant_id=tenant_id, version=1,
                enrollment_id="enr-1", currency="DZD", base_amount=1200,
                discount_amount=0, registration_fee=0, status="ACTIVE",
            ),
            Invoice(
                id="inv-1", school_id=tenant_id, tenant_id=tenant_id, version=1,
                contract_id="ctr-1", number="INV-1", due_date=date(2026, 9, 1),
                amount=1200, balance=1200, status="PENDING",
            ),
            Payment(
                id=payment_id, school_id=tenant_id, tenant_id=tenant_id, version=1,
                invoice_id="inv-1", amount=1200, method="CASH",
                reference="ref-1", paid_at=datetime(2026, 9, 1, 10, 0, 0),
            ),
        ])
        session.commit()


def _make_template(client, token, body=RECEIPT_BODY, code="receipt") -> str:
    tid = client.post("/templates", json={"code": code, "name": "Receipt"}, headers=_auth(token)).json()["id"]
    client.post(
        f"/templates/{tid}/versions",
        json={
            "body_html": body,
            "allowed_schema": RECEIPT_SCHEMA,
            "bindings": {},
            "output_capabilities": ["html"],
            "asset_refs": [],
            "localization_variants": {"en": {"direction": "ltr", "default": True}},
        },
        headers=_auth(token),
    )
    client.post(f"/templates/{tid}/versions/1/publish", headers=_auth(token))
    return tid


def _configure(client, token, template_id, numbering=False):
    resp = client.put(
        "/receipts/config",
        json={
            "template_id": template_id, "template_version": 1,
            "numbering_enabled": numbering, "numbering_prefix": "REC-",
        },
        headers=_auth(token),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=PERMS,
    )
    token = _switch(
        client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
    )
    return client, token


class TestReceiptsAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/receipts").status_code == 401

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert client.get("/receipts", headers=_auth(token)).status_code == 403

    def test_requires_generate_permission(self, client, test_engine, admin_ctx):
        client, token = admin_ctx
        _seed_finance(test_engine)
        template_id = _make_template(client, token)
        _configure(client, token, template_id)
        _provision_user(
            test_engine, "viewer2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("receipt.view",),
        )
        vt = _switch(
            client, _login(client, "viewer2@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-1"},
            headers=_auth(vt),
        )
        assert resp.status_code == 403

    def test_requires_download_permission(self, client, test_engine, admin_ctx):
        client, token = admin_ctx
        _seed_finance(test_engine)
        template_id = _make_template(client, token)
        _configure(client, token, template_id)
        receipt = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-1"},
            headers=_auth(token),
        ).json()
        _provision_user(
            test_engine, "viewer3@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("receipt.view",),
        )
        vt = _switch(
            client, _login(client, "viewer3@example.com", "password1"), SCHOOL_A,
        )
        assert client.get(f"/receipts/{receipt['id']}/download", headers=_auth(vt)).status_code == 403


class TestReceiptsLifecycle:
    def test_generate_list_download(self, admin_ctx, test_engine):
        client, token = admin_ctx
        _seed_finance(test_engine)
        template_id = _make_template(client, token)
        _configure(client, token, template_id)
        receipt = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-1"},
            headers=_auth(token),
        )
        assert receipt.status_code == 201, receipt.text
        body = receipt.json()
        assert body["document_type"] == "payment_receipt"
        assert body["source_ref"] == "pay-1"
        assert len(body["sha256"]) == 64
        listing = client.get("/receipts", headers=_auth(token))
        assert listing.status_code == 200 and len(listing.json()) == 1
        dl = client.get(f"/receipts/{body['id']}/download", headers=_auth(token))
        assert dl.status_code == 200
        assert "Ann Applicant" in dl.text

    def test_idempotent_generation(self, admin_ctx, test_engine):
        client, token = admin_ctx
        _seed_finance(test_engine)
        template_id = _make_template(client, token)
        _configure(client, token, template_id)
        a = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-1"},
            headers=_auth(token),
        ).json()
        b = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-1"},
            headers=_auth(token),
        ).json()
        assert a["id"] == b["id"]
        assert len(client.get("/receipts", headers=_auth(token)).json()) == 1

    def test_payment_not_found(self, admin_ctx, test_engine):
        client, token = admin_ctx
        template_id = _make_template(client, token)
        _configure(client, token, template_id)
        resp = client.post(
            "/receipts/generate",
            json={"payment_id": "ghost", "idempotency_key": "k-1"},
            headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_config_missing_rejected(self, admin_ctx, test_engine):
        client, token = admin_ctx
        _seed_finance(test_engine)
        resp = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-1"},
            headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_numbering_enabled_via_config(self, admin_ctx, test_engine):
        client, token = admin_ctx
        _seed_finance(test_engine)
        template_id = _make_template(client, token)
        _configure(client, token, template_id, numbering=True)
        r1 = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-1"},
            headers=_auth(token),
        ).json()
        r2 = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-2"},
            headers=_auth(token),
        ).json()
        dl1 = client.get(f"/receipts/{r1['id']}/download", headers=_auth(token)).text
        dl2 = client.get(f"/receipts/{r2['id']}/download", headers=_auth(token)).text
        assert "REC-000001" in dl1
        assert "REC-000002" in dl2

    def test_tenant_isolation_idor(self, client, test_engine, admin_ctx):
        client, token_a = admin_ctx
        _seed_finance(test_engine, SCHOOL_A, "pay-1")
        template_id = _make_template(client, token_a)
        _configure(client, token_a, template_id)
        receipt = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-1"},
            headers=_auth(token_a),
        ).json()
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=PERMS,
        )
        token_b = _switch(
            client, _login(client, "admin-b@example.com", "password1"), SCHOOL_B,
        )
        assert client.get(f"/receipts/{receipt['id']}", headers=_auth(token_b)).status_code == 403
        assert client.get(f"/receipts/{receipt['id']}/download", headers=_auth(token_b)).status_code == 403
        assert client.get("/receipts", headers=_auth(token_b)).json() == []
        # tenant B cannot generate a receipt from tenant A's payment
        resp = client.post(
            "/receipts/generate",
            json={"payment_id": "pay-1", "idempotency_key": "k-b"},
            headers=_auth(token_b),
        )
        assert resp.status_code == 400
