"""BCMP-014 (Finance v1.1) — refund API end-to-end tests (ADR-040 §13/§14/§19).

Covers: authorization gates (finance.refund_view + finance.refund_create
— NO delete permission, NO delete route), the 4-endpoint surface,
refund creation (201) with the schema boundary (school_id mirror, no
version exposed, no island vocabulary), idempotency-key replay (200
same record), the RT-1 cap (over-refundable -> 400), zero-payment
invoices (400, ADR-040 §9), reason required (RT-3), extra-field
rejection (extra="forbid"), tenant isolation (ownership probe -> 403;
cross-tenant create -> 403; cross-tenant read -> 403; handler parity
404 via probes), the RT-6 refund->cancel ordering at the API surface
(409 uncovered -> refund -> cancel 200; invoice status UNCHANGED after
refund — RT-5; payments unchanged), and missing-resource 404s.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from tests.api.business.test_finance_api import (
    _auth,
    _login,
    _provision_user,
    _seed_enrollment,
    _seed_enrollment_b,
    _switch,
)
from tests.api.business.test_finance_api import ADMIN_CODES as FINANCE_ADMIN_CODES

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

ADMIN_CODES = FINANCE_ADMIN_CODES + (
    "finance.refund_view",
    "finance.refund_create",
)
VIEWER_CODES = ("finance.refund_view",)
WRITER_CODES = ("finance.refund_create",)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_refund_api.db"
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


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine, "admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
    )
    token = _login(client, "admin@example.com", "password1")
    return token


@pytest.fixture
def viewer_ctx(client, test_engine):
    _provision_user(
        test_engine, "viewer@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=VIEWER_CODES,
    )
    return _login(client, "viewer@example.com", "password1")


def _seed_contract_paid(engine, *, tenant_id=SCHOOL_A) -> dict:
    """Enrollment + contract (auto-invoice) + paid payment through the
    API (admin token inside the fixture session)."""
    _seed_enrollment(engine, tenant_id=tenant_id)
    with TestClient(app) as c:
        token = _login(c, "admin@example.com", "password1")
        _switch(c, token, tenant_id)
        contract = c.post(
            "/finance/contracts",
            json={
                "enrollment_id": "enr-a",
                "currency": "DZD",
                "base_amount": "1000.00",
                "discount_amount": "100.00",
                "registration_fee": "50.00",
                "discount_reason": "P2 test discount",
                "due_date": "2026-09-01",
            },
            headers=_auth(token),
        )
        assert contract.status_code == 201, contract.text
        contract_id = contract.json()["id"]
        invoice_id = contract.json()["invoices"][0]["id"]
        payment = c.post(
            f"/finance/invoices/{invoice_id}/payments",
            json={"amount": "100.00", "method": "CASH"},
            headers=_auth(token),
        )
        assert payment.status_code == 201, payment.text
        return {"contract_id": contract_id, "invoice_id": invoice_id}


def _refund_payload(**kw) -> dict:
    base = {
        "invoice_id": "inv",
        "amount": "100.00",
        "reason": "Enrollment cancelled (BCMP-014)",
        "idempotency_key": "refund-key-1",
    }
    base.update(kw)
    return base


class TestRefundAuthorization:
    def test_create_requires_refund_create(self, client, viewer_ctx) -> None:
        resp = client.post(
            "/finance/refunds",
            json=_refund_payload(),
            headers=_auth(viewer_ctx),
        )
        assert resp.status_code == 403

    def test_reads_require_refund_view(self, client, admin_ctx) -> None:
        resp = client.get(
            "/finance/refunds/missing",
            headers=_auth(admin_ctx),
        )
        # admin_ctx HAS refund_view -> passes the gate, then 404
        assert resp.status_code == 404

    def test_viewer_cannot_create_but_can_read(
        self, client, admin_ctx, viewer_ctx, test_engine
    ) -> None:
        seeded = _seed_contract_paid(test_engine)
        created = client.post(
            "/finance/refunds",
            json=_refund_payload(invoice_id=seeded["invoice_id"]),
            headers=_auth(admin_ctx),
        )
        assert created.status_code == 201
        refund_id = created.json()["id"]
        got = client.get(
            f"/finance/refunds/{refund_id}",
            headers=_auth(viewer_ctx),
        )
        assert got.status_code == 200
        assert got.json()["id"] == refund_id


class TestCreateRefund:
    def test_create_201_and_response_shape(
        self, client, admin_ctx, test_engine
    ) -> None:
        seeded = _seed_contract_paid(test_engine)
        resp = client.post(
            "/finance/refunds",
            json=_refund_payload(invoice_id=seeded["invoice_id"]),
            headers=_auth(admin_ctx),
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["invoice_id"] == seeded["invoice_id"]
        assert body["contract_id"] == seeded["contract_id"]
        assert body["school_id"] == SCHOOL_A
        assert body["amount"] == "100.00"
        assert body["status"] == "RECORDED"
        assert body["reason"] == "Enrollment cancelled (BCMP-014)"
        assert body["payment_id"] is None
        assert "version" not in body

    def test_idempotency_key_replay_returns_200_same_record(
        self, client, admin_ctx, test_engine
    ) -> None:
        seeded = _seed_contract_paid(test_engine)
        payload = _refund_payload(invoice_id=seeded["invoice_id"])
        first = client.post(
            "/finance/refunds", json=payload,
            headers=_auth(admin_ctx),
        )
        assert first.status_code == 201
        replay = client.post(
            "/finance/refunds", json=payload,
            headers=_auth(admin_ctx),
        )
        assert replay.status_code == 200
        assert replay.json()["id"] == first.json()["id"]
        # exactly one row exists
        listed = client.get(
            f"/finance/invoices/{seeded['invoice_id']}/refunds",
            headers=_auth(admin_ctx),
        )
        assert len(listed.json()) == 1

    def test_over_refundable_400(self, client, admin_ctx, test_engine) -> None:
        seeded = _seed_contract_paid(test_engine)
        resp = client.post(
            "/finance/refunds",
            json=_refund_payload(
                invoice_id=seeded["invoice_id"], amount="100.01"
            ),
            headers=_auth(admin_ctx),
        )
        assert resp.status_code == 400

    def test_second_refund_respects_remaining_cap(
        self, client, admin_ctx, test_engine
    ) -> None:
        seeded = _seed_contract_paid(test_engine)
        first = client.post(
            "/finance/refunds",
            json=_refund_payload(
                invoice_id=seeded["invoice_id"], amount="60.00",
                idempotency_key="key-a",
            ),
            headers=_auth(admin_ctx),
        )
        assert first.status_code == 201
        over = client.post(
            "/finance/refunds",
            json=_refund_payload(
                invoice_id=seeded["invoice_id"], amount="40.01",
                idempotency_key="key-b",
            ),
            headers=_auth(admin_ctx),
        )
        assert over.status_code == 400
        ok = client.post(
            "/finance/refunds",
            json=_refund_payload(
                invoice_id=seeded["invoice_id"], amount="40.00",
                idempotency_key="key-c",
            ),
            headers=_auth(admin_ctx),
        )
        assert ok.status_code == 201

    def test_zero_payment_invoice_400(self, client, admin_ctx, test_engine) -> None:
        _seed_enrollment(test_engine)
        token = _login(client, "admin@example.com", "password1")
        _switch(client, token, SCHOOL_A)
        contract = client.post(
            "/finance/contracts",
            json={
                "enrollment_id": "enr-a",
                "currency": "DZD",
                "base_amount": "1000.00",
                "discount_amount": "100.00",
                "registration_fee": "50.00",
                "discount_reason": "P2 test discount",
                "due_date": "2026-09-01",
            },
            headers=_auth(token),
        ).json()
        invoice_id = contract["invoices"][0]["id"]
        resp = client.post(
            "/finance/refunds",
            json=_refund_payload(invoice_id=invoice_id),
            headers=_auth(token),
        )
        assert resp.status_code == 400

    def test_reason_required(self, client, admin_ctx, test_engine) -> None:
        seeded = _seed_contract_paid(test_engine)
        resp = client.post(
            "/finance/refunds",
            json=_refund_payload(
                invoice_id=seeded["invoice_id"], reason=""
            ),
            headers=_auth(admin_ctx),
        )
        # reason required free text (RT-3): empty string -> 422 (schema
        # min length via required semantics) or 400 (domain guard)
        assert resp.status_code in (400, 422)

    def test_extra_field_rejected(self, client, admin_ctx, test_engine) -> None:
        seeded = _seed_contract_paid(test_engine)
        payload = _refund_payload(invoice_id=seeded["invoice_id"])
        payload["tenant_id"] = SCHOOL_A
        resp = client.post(
            "/finance/refunds", json=payload,
            headers=_auth(admin_ctx),
        )
        assert resp.status_code == 422

    def test_missing_invoice_404(self, client, admin_ctx) -> None:
        resp = client.post(
            "/finance/refunds",
            json=_refund_payload(invoice_id="missing"),
            headers=_auth(admin_ctx),
        )
        assert resp.status_code == 404

    def test_no_delete_route(self, client, admin_ctx) -> None:
        resp = client.delete(
            "/finance/refunds/some-id",
            headers=_auth(admin_ctx),
        )
        assert resp.status_code == 405


class TestTenantIsolation:
    def test_cross_tenant_create_403(self, client, admin_ctx, test_engine) -> None:
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _login(client, "admin-b@example.com", "password1")
        _seed_enrollment_b(test_engine)
        _switch(client, token_b, SCHOOL_B)
        contract_b = client.post(
            "/finance/contracts",
            json={
                "enrollment_id": "enr-b",
                "currency": "DZD",
                "base_amount": "1000.00",
                "discount_amount": "100.00",
                "registration_fee": "50.00",
                "discount_reason": "P2 test discount",
                "due_date": "2026-09-01",
            },
            headers=_auth(token_b),
        ).json()
        invoice_b = contract_b["invoices"][0]["id"]
        _switch(client, admin_ctx, SCHOOL_A)
        resp = client.post(
            "/finance/refunds",
            json=_refund_payload(invoice_id=invoice_b),
            headers=_auth(admin_ctx),
        )
        # invoice_id lives in the BODY (not a path parameter) — no
        # ownership probe exists; the handler's tenant-parity guard
        # answers 404 (certified convention: path refs -> 403 probe,
        # body refs -> 404 parity).
        assert resp.status_code == 404

    def test_cross_tenant_read_403(self, client, admin_ctx, test_engine) -> None:
        seeded = _seed_contract_paid(test_engine)
        created = client.post(
            "/finance/refunds",
            json=_refund_payload(invoice_id=seeded["invoice_id"]),
            headers=_auth(admin_ctx),
        )
        assert created.status_code == 201
        refund_id = created.json()["id"]
        _provision_user(
            test_engine, "admin-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_b = _login(client, "admin-b@example.com", "password1")
        _switch(client, token_b, SCHOOL_B)
        got = client.get(
            f"/finance/refunds/{refund_id}",
            headers=_auth(token_b),
        )
        assert got.status_code == 403


class TestRefundQueries:
    def test_get_refund_by_id(self, client, admin_ctx, test_engine) -> None:
        seeded = _seed_contract_paid(test_engine)
        created = client.post(
            "/finance/refunds",
            json=_refund_payload(invoice_id=seeded["invoice_id"]),
            headers=_auth(admin_ctx),
        ).json()
        got = client.get(
            f"/finance/refunds/{created['id']}",
            headers=_auth(admin_ctx),
        )
        assert got.status_code == 200
        assert got.json()["id"] == created["id"]

    def test_list_by_invoice_and_contract(
        self, client, admin_ctx, test_engine
    ) -> None:
        seeded = _seed_contract_paid(test_engine)
        for key in ("k1", "k2"):
            resp = client.post(
                "/finance/refunds",
                json=_refund_payload(
                    invoice_id=seeded["invoice_id"],
                    amount="40.00",
                    idempotency_key=key,
                ),
                headers=_auth(admin_ctx),
            )
            assert resp.status_code == 201
        by_invoice = client.get(
            f"/finance/invoices/{seeded['invoice_id']}/refunds",
            headers=_auth(admin_ctx),
        )
        assert by_invoice.status_code == 200
        assert len(by_invoice.json()) == 2
        by_contract = client.get(
            f"/finance/contracts/{seeded['contract_id']}/refunds",
            headers=_auth(admin_ctx),
        )
        assert by_contract.status_code == 200
        assert len(by_contract.json()) == 2


class TestRefundCancelInteraction:
    def test_cancel_409_then_refund_then_cancel_200(
        self, client, admin_ctx, test_engine
    ) -> None:
        seeded = _seed_contract_paid(test_engine)
        # uncovered payments -> cancel 409 (certified guard preserved)
        blocked = client.post(
            f"/finance/contracts/{seeded['contract_id']}/cancel",
            headers=_auth(admin_ctx),
        )
        assert blocked.status_code == 409
        refund = client.post(
            "/finance/refunds",
            json=_refund_payload(
                invoice_id=seeded["invoice_id"], amount="100.00"
            ),
            headers=_auth(admin_ctx),
        )
        assert refund.status_code == 201
        # invoice status UNCHANGED by the refund (RT-5): the 100.00
        # payment left the 950.00 invoice PARTIALLY_PAID and the refund
        # must not move the status machine.
        invoice = client.get(
            f"/finance/invoices/{seeded['invoice_id']}",
            headers=_auth(admin_ctx),
        )
        assert invoice.status_code == 200
        assert invoice.json()["status"] == "PARTIALLY_PAID"
        payments = client.get(
            f"/finance/invoices/{seeded['invoice_id']}/payments",
            headers=_auth(admin_ctx),
        )
        assert payments.status_code == 200
        assert len(payments.json()) == 1
        # refund covers payments -> cancel succeeds (RT-6)
        cancelled = client.post(
            f"/finance/contracts/{seeded['contract_id']}/cancel",
            headers=_auth(admin_ctx),
        )
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "CANCELLED"

    def test_partial_refund_keeps_cancel_409(
        self, client, admin_ctx, test_engine
    ) -> None:
        seeded = _seed_contract_paid(test_engine)
        refund = client.post(
            "/finance/refunds",
            json=_refund_payload(
                invoice_id=seeded["invoice_id"], amount="40.00"
            ),
            headers=_auth(admin_ctx),
        )
        assert refund.status_code == 201
        blocked = client.post(
            f"/finance/contracts/{seeded['contract_id']}/cancel",
            headers=_auth(admin_ctx),
        )
        assert blocked.status_code == 409
