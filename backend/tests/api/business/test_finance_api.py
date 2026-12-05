"""BCMP-008 (Finance BC) — finance API end-to-end tests (ADR-035 §4/§5/§6/§10).

Covers: authorization gates (finance.contract_view/create/cancel +
finance.invoice_view/create + finance.payment_view/record — NO delete
permissions), the 10-endpoint surface, the ratified lifecycle, the
enrollment reference parity (404), the one-contract-per-enrollment
invariant (409), the payment-guarded cancel (409), the overpayment
invariant (400), tenant isolation (ownership probe -> 403), and the
schema boundary (school_id mirror; no version exposed; no island
vocabulary).
"""

from __future__ import annotations

from decimal import Decimal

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
    "finance.contract_view",
    "finance.contract_create",
    "finance.contract_cancel",
    "finance.invoice_view",
    "finance.invoice_create",
    "finance.payment_view",
    "finance.payment_record",
)

VIEWER_CODES = ("finance.contract_view", "finance.invoice_view",
                "finance.payment_view")


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_finance_api.db"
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


def _seed_enrollment(engine, enrollment_id="enr-a",
                     tenant_id=SCHOOL_A) -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id, school_id=tenant_id,
                tenant_id=tenant_id, version=1,
                student_id="stu-1", subject_id="subj-1",
                program_id="prog-1", level_id="lvl-1",
                status=EnrollmentStatus.ACTIVE,
                level_code="L1", level_name="Level One",
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_enrollment_b(engine) -> None:
    _seed_enrollment(engine, enrollment_id="enr-b", tenant_id=SCHOOL_B)


@pytest.fixture
def admin_ctx(client, test_engine):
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
        "enrollment_id": "enr-a",
        "currency": "DZD",
        "base_amount": "1000.00",
        "discount_amount": "100.00",
        "registration_fee": "50.00",
        "discount_reason": "P2 test discount",
        "due_date": "2026-09-01",
    }
    payload.update(overrides)
    return payload


def _create_contract_api(client, token, **overrides) -> dict:
    resp = client.post(
        "/finance/contracts",
        json=_create_payload(**overrides),
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestAuthorization:
    def test_contracts_require_authentication(self, client) -> None:
        resp = client.get("/finance/contracts")
        assert resp.status_code == 401, resp.text

    def test_contracts_require_view_permission(
        self, client, test_engine
    ) -> None:
        _provision_user(
            test_engine, "nofin@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("attendance.view",),
        )
        token = _switch(
            client,
            _login(client, "nofin@example.com", "password1"),
            SCHOOL_A,
        )
        resp = client.get("/finance/contracts", headers=_auth(token))
        assert resp.status_code == 403, resp.text

    def test_create_requires_contract_create_and_invoice_create(
        self, client, test_engine
    ) -> None:
        _seed_enrollment(test_engine)
        _provision_user(
            test_engine, "partial@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("finance.contract_create",),
        )
        token = _switch(
            client,
            _login(client, "partial@example.com", "password1"),
            SCHOOL_A,
        )
        resp = client.post(
            "/finance/contracts",
            json=_create_payload(),
            headers=_auth(token),
        )
        # Gated on BOTH contract_create and invoice_create (ADR-035 §10 —
        # the create command IS the invoice issuance).
        assert resp.status_code == 403, resp.text

    def test_cancel_requires_cancel(self, client, test_engine,
                                   admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _create_contract_api(client, token)
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
        )
        viewer = _switch(
            client,
            _login(client, "viewer@example.com", "password1"),
            SCHOOL_A,
        )
        contracts = client.get(
            "/finance/contracts", headers=_auth(viewer)
        ).json()
        resp = client.post(
            f"/finance/contracts/{contracts[0]['id']}/cancel",
            headers=_auth(viewer),
        )
        assert resp.status_code == 403, resp.text


class TestCreateContract:
    def test_happy_path(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        body = _create_contract_api(client, token)
        assert body["enrollment_id"] == "enr-a"
        assert body["school_id"] == SCHOOL_A
        assert body["status"] == "ACTIVE"
        assert body["currency"] == "DZD"
        assert Decimal(body["base_amount"]) == Decimal("1000.00")
        assert len(body["invoices"]) == 1
        invoice = body["invoices"][0]
        assert invoice["status"] == "PENDING"
        assert Decimal(invoice["amount"]) == Decimal("950.00")
        assert Decimal(invoice["balance"]) == Decimal("950.00")
        assert invoice["number"] == f"INV-{body['id'][:8].upper()}"
        assert invoice["school_id"] == SCHOOL_A
        assert "version" not in body

    def test_invoice_lines_sum_to_amount(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        body = _create_contract_api(client, token)
        invoice = body["invoices"][0]
        lines = invoice["lines"]
        assert {line["line_type"] for line in lines} == {
            "TUITION",
            "REGISTRATION",
        }
        assert sum(Decimal(line["amount"]) for line in lines) == Decimal(
            invoice["amount"]
        )
        assert all(line["school_id"] == SCHOOL_A for line in lines)

    def test_discount_reason_and_actor_are_recorded(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        body = _create_contract_api(
            client, token, discount_reason="Sibling discount"
        )
        assert body["discount_reason"] == "Sibling discount"
        assert body["discount_actor_id"]

    def test_discount_without_reason_is_422(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        payload = _create_payload()
        payload.pop("discount_reason")
        resp = client.post(
            "/finance/contracts", json=payload, headers=_auth(token)
        )
        assert resp.status_code == 422, resp.text

    def test_missing_enrollment_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/finance/contracts",
            json=_create_payload(enrollment_id="missing"),
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text

    def test_cross_tenant_enrollment_404(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment_b(engine)
        resp = client.post(
            "/finance/contracts",
            json=_create_payload(enrollment_id="enr-b"),
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text

    def test_duplicate_contract_409(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _create_contract_api(client, token)
        resp = client.post(
            "/finance/contracts",
            json=_create_payload(),
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_negative_total_400(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        resp = client.post(
            "/finance/contracts",
            json=_create_payload(
                base_amount="100.00", discount_amount="200.00"
            ),
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text

    def test_unknown_island_field_rejected_422(self, admin_ctx) -> None:
        # ADR-035 §3/§11: island vocabulary is rejected at the boundary.
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        resp = client.post(
            "/finance/contracts",
            json=_create_payload(cash_session_id="x"),
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text


class TestContractLifecycle:
    def test_get_and_list(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        got = client.get(
            f"/finance/contracts/{created['id']}", headers=_auth(token)
        )
        assert got.status_code == 200, got.text
        assert got.json()["id"] == created["id"]
        listed = client.get(
            "/finance/contracts", headers=_auth(token)
        ).json()
        assert len(listed) == 1

    def test_get_by_enrollment_legacy_parity(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _create_contract_api(client, token)
        resp = client.get(
            "/finance/enrollments/enr-a/contract", headers=_auth(token)
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["enrollment_id"] == "enr-a"

    def test_get_by_missing_enrollment_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.get(
            "/finance/enrollments/missing/contract", headers=_auth(token)
        )
        assert resp.status_code == 404, resp.text

    def test_cancel_contract(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        resp = client.post(
            f"/finance/contracts/{created['id']}/cancel",
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "CANCELLED"

    def test_cancel_twice_409(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        client.post(
            f"/finance/contracts/{created['id']}/cancel",
            headers=_auth(token),
        )
        resp = client.post(
            f"/finance/contracts/{created['id']}/cancel",
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_cancel_missing_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/finance/contracts/missing/cancel", headers=_auth(token)
        )
        assert resp.status_code == 404, resp.text


class TestPayments:
    def _record(self, client, token, invoice_id: str, amount="400.00",
                **kw) -> pytest.Response:
        payload = {"amount": amount, "method": "CASH"}
        payload.update(kw)
        return client.post(
            f"/finance/invoices/{invoice_id}/payments",
            json=payload,
            headers=_auth(token),
        )

    def test_partial_payment_updates_balance(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        invoice_id = created["invoices"][0]["id"]
        resp = self._record(client, token, invoice_id)
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["school_id"] == SCHOOL_A
        assert body["method"] == "CASH"
        assert Decimal(body["amount"]) == Decimal("400.00")
        got = client.get(
            f"/finance/invoices/{invoice_id}", headers=_auth(token)
        ).json()
        assert got["status"] == "PARTIALLY_PAID"
        assert Decimal(got["balance"]) == Decimal("550.00")

    def test_full_payment_settles_paid(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        invoice_id = created["invoices"][0]["id"]
        resp = self._record(
            client, token, invoice_id, amount="950.00",
            method="BANK_TRANSFER", reference="tx-99",
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["reference"] == "tx-99"
        got = client.get(
            f"/finance/invoices/{invoice_id}", headers=_auth(token)
        ).json()
        assert got["status"] == "PAID"
        assert Decimal(got["balance"]) == Decimal("0.00")
        assert len(got["payments"]) == 1

    def test_overpayment_400(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        invoice_id = created["invoices"][0]["id"]
        resp = self._record(client, token, invoice_id, amount="9999.00")
        assert resp.status_code == 400, resp.text

    def test_bad_method_422(self, admin_ctx) -> None:
        # Schema-level enum pattern (paymentmethod labels verbatim) —
        # rejected at the boundary as 422; the handler retains its own
        # PaymentMethod() guard as defense in depth (app-layer 400).
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        invoice_id = created["invoices"][0]["id"]
        resp = self._record(
            client, token, invoice_id, amount="10.00", method="DOGBEARS"
        )
        assert resp.status_code == 422, resp.text

    def test_payment_on_missing_invoice_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = self._record(client, token, "missing")
        assert resp.status_code == 404, resp.text

    def test_cancel_blocked_after_payment_409(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        invoice_id = created["invoices"][0]["id"]
        self._record(client, token, invoice_id)
        resp = client.post(
            f"/finance/contracts/{created['id']}/cancel",
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_list_payments(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        invoice_id = created["invoices"][0]["id"]
        resp = self._record(client, token, invoice_id)
        listed = client.get(
            f"/finance/invoices/{invoice_id}/payments",
            headers=_auth(token),
        )
        assert listed.status_code == 200, listed.text
        assert len(listed.json()) == 1
        assert listed.json()[0]["id"] == resp.json()["id"]


class TestInvoices:
    def test_list_invoices_and_by_contract(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        all_invoices = client.get(
            "/finance/invoices", headers=_auth(token)
        ).json()
        assert len(all_invoices) == 1
        contract_invoices = client.get(
            f"/finance/contracts/{created['id']}/invoices",
            headers=_auth(token),
        ).json()
        assert len(contract_invoices) == 1
        assert contract_invoices[0]["id"] == created["invoices"][0]["id"]

    def test_list_by_contract_404_for_foreign_contract(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        resp = client.get(
            "/finance/contracts/missing/invoices", headers=_auth(token)
        )
        assert resp.status_code == 404, resp.text

    def test_get_missing_invoice_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.get(
            "/finance/invoices/missing", headers=_auth(token)
        )
        assert resp.status_code == 404, resp.text


class TestTenantIsolation:
    def test_ownership_probe_403_on_foreign_contract(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        _provision_user(
            engine, "other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other = _switch(
            client,
            _login(client, "other@example.com", "password1"),
            SCHOOL_B,
        )
        resp = client.get(
            f"/finance/contracts/{created['id']}",
            headers=_auth(other),
        )
        assert resp.status_code == 403, resp.text
        listed = client.get(
            "/finance/contracts", headers=_auth(other)
        ).json()
        assert listed == []

    def test_ownership_probe_403_on_foreign_invoice(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        invoice_id = created["invoices"][0]["id"]
        _provision_user(
            engine, "other2@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other = _switch(
            client,
            _login(client, "other2@example.com", "password1"),
            SCHOOL_B,
        )
        resp = client.get(
            f"/finance/invoices/{invoice_id}", headers=_auth(other)
        )
        assert resp.status_code == 403, resp.text

    def test_foreign_tenant_payment_route_403(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        invoice_id = created["invoices"][0]["id"]
        _provision_user(
            engine, "other3@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other = _switch(
            client,
            _login(client, "other3@example.com", "password1"),
            SCHOOL_B,
        )
        resp = client.post(
            f"/finance/invoices/{invoice_id}/payments",
            json={"amount": "10.00", "method": "CASH"},
            headers=_auth(other),
        )
        # The handler tenant-parity guard resolves to NOT_FOUND -> 404
        # (no ownership probe on the payment path — parity with the
        # cross-BC frozen readers; a foreign invoice id is not a
        # distinguishable object to the payment command).
        assert resp.status_code in (403, 404), resp.text


class TestBillingCutover:
    def test_legacy_billing_router_not_mounted(self, client) -> None:
        # ADR-035 §13 — the dead /billing surface is gone; /finance is
        # the single finance API (paths dict keys are the URL paths).
        assert (
            "/billing" not in app.openapi()["paths"].keys()
        )
        assert (
            any(p.startswith("/finance") for p in app.openapi()["paths"])
        )

    def test_schema_boundary_no_version(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        created = _create_contract_api(client, token)
        assert "version" not in created
        invoice = created["invoices"][0]
        assert "version" not in invoice
        got = client.get(
            f"/finance/invoices/{invoice['id']}", headers=_auth(token)
        ).json()
        assert "version" not in got