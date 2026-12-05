"""S4 + S5 + S7 — package price, book sales and refund details (API level).

Seeds the real Core tables (groups / book_packages / book_products /
book_source_books / enrollments) so the Finance read models run their
actual SQL against the sqlite test schema.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text, update
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.infrastructure.persistence.enrollment.enrollment_table import (
    enrollment_table,
)
from app.infrastructure.persistence.group.group_table import group_table
from app.infrastructure.persistence.program.books_tables import (
    book_packages_table,
    book_products_table,
    book_source_books_table,
)
from app.main import app
from tests.api.business.test_finance_api import (
    _auth,
    _login,
    _provision_user,
    _seed_enrollment,
    _switch,
)

SCHOOL_A = "tenant-a"
LEVEL = "lvl-1"

ADMIN_CODES = (
    "finance.contract_view",
    "finance.contract_create",
    "finance.contract_cancel",
    "finance.invoice_view",
    "finance.invoice_create",
    "finance.payment_view",
    "finance.payment_record",
    "finance.refund_view",
    "finance.refund_create",
    "finance.book_sale_create",
    "finance.book_sale_view",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_finance_s4_s5_s7.db"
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
    token = _switch(
        client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
    )
    return client, token, test_engine


def _now() -> datetime:
    return datetime.now(UTC)


def _seed_group(
    engine,
    *,
    group_id="grp-1",
    book_package_id: str | None = None,
    level_id=LEVEL,
) -> None:
    with engine.begin() as conn:
        conn.execute(
            group_table.insert().values(
                id=group_id,
                school_id=SCHOOL_A,
                subject_id="subj-1",
                program_id="prog-1",
                level_id=level_id,
                book_package_id=book_package_id,
                code=group_id.upper(),
                segment=None,
                legacy_source_code=None,
                name="Group One",
                branch=None,
                min_capacity=1,
                max_capacity=30,
                status="ACTIVE",
                is_active=True,
                created_at=_now(),
                created_by=None,
                updated_at=_now(),
                updated_by=None,
                tenant_id=SCHOOL_A,
                version=1,
            )
        )


def _assign_enrollment_group(engine, enrollment_id="enr-a") -> None:
    with engine.begin() as conn:
        conn.execute(
            update(enrollment_table)
            .where(enrollment_table.c.id == enrollment_id)
            .values(current_group_id="grp-1")
        )


def _seed_package(
    engine,
    *,
    entity_id="pkg-ent-1",
    price="1500.00",
    currency="DZD",
    effective_from: date = date(2026, 1, 1),
    code: str | None = None,
    status: str = "ACTIVE",
) -> str:
    version_id = str(uuid.uuid4())
    with engine.begin() as conn:
        conn.execute(
            book_packages_table.insert().values(
                id=version_id,
                entity_id=entity_id,
                school_id=SCHOOL_A,
                tenant_id=SCHOOL_A,
                level_id=LEVEL,
                name="Grade 1 package",
                code=code or f"PKG-{version_id[:6]}",
                description=None,
                display_order=1,
                price_amount=price,
                currency=currency,
                effective_from=effective_from,
                status=status,
                created_at=_now(),
                created_by=None,
                updated_at=_now(),
                updated_by=None,
                version=1,
            )
        )
    return version_id


def _seed_product(engine, *, entity_id="prod-ent-1", level_id=LEVEL) -> str:
    source_id = str(uuid.uuid4())
    version_id = str(uuid.uuid4())
    with engine.begin() as conn:
        conn.execute(
            book_source_books_table.insert().values(
                id=source_id,
                school_id=SCHOOL_A,
                tenant_id=SCHOOL_A,
                title=f"Source {source_id[:6]}",
                publisher_ref=None,
                resource_type=None,
                cefr=None,
                is_active=True,
                created_at=_now(),
                created_by=None,
                updated_at=_now(),
                updated_by=None,
                version=1,
            )
        )
        conn.execute(
            book_products_table.insert().values(
                id=version_id,
                entity_id=entity_id,
                school_id=SCHOOL_A,
                tenant_id=SCHOOL_A,
                level_id=level_id,
                source_book_id=source_id,
                name="Student book",
                code=f"PRD-{version_id[:6]}",
                display_order=1,
                scope_id=None,
                effective_from=date(2026, 1, 1),
                status="ACTIVE",
                created_at=_now(),
                created_by=None,
                updated_at=_now(),
                updated_by=None,
                version=1,
            )
        )
    return version_id


def _create_contract(client, token, *, base="10000.00", registration="500.00",
                     discount="0.00", reason=None) -> dict:
    payload = {
        "enrollment_id": "enr-a",
        "currency": "DZD",
        "base_amount": base,
        "discount_amount": discount,
        "registration_fee": registration,
        "due_date": "2026-09-01",
    }
    if reason is not None:
        payload["discount_reason"] = reason
    resp = client.post(
        "/finance/contracts", json=payload, headers=_auth(token)
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestS4PackagePrice:
    def test_contract_captures_package_price_and_books_line(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _seed_group(engine, book_package_id="pkg-ent-1")
        _assign_enrollment_group(engine)
        version_id = _seed_package(engine)
        contract = _create_contract(client, token)
        assert contract["book_fee"] == "1500.00"
        assert contract["book_package_version_id"] == version_id
        invoice = contract["invoices"][0]
        assert invoice["amount"] == "12000.00"
        lines = invoice["lines"]
        assert sum((Decimal(l["amount"]) for l in lines)) == Decimal("12000.00")
        books = [l for l in lines if l["line_type"] == "BOOKS"]
        assert len(books) == 1 and books[0]["amount"] == "1500.00"

    def test_contract_without_priced_package_has_no_book_fee(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _seed_group(engine, book_package_id="pkg-ent-1")
        _assign_enrollment_group(engine)
        _seed_package(engine, price=None)
        contract = _create_contract(client, token)
        assert contract["book_fee"] is None
        assert contract["book_package_version_id"] is None
        assert contract["invoices"][0]["amount"] == "10500.00"
        assert all(
            l["line_type"] != "BOOKS"
            for l in contract["invoices"][0]["lines"]
        )

    def test_current_unpriced_version_does_not_inherit_old_price(
        self, admin_ctx
    ) -> None:
        # F-DP-03 §3/4: the CURRENT version is the price source. A newer
        # configuration-only version (no price) must mean "no fee", never a
        # silent charge of the older version's price.
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _seed_group(engine, book_package_id="pkg-ent-1")
        _assign_enrollment_group(engine)
        _seed_package(
            engine, price="1500.00",
            effective_from=date(2026, 1, 1), code="PKG-OLD",
        )
        _seed_package(
            engine, price=None,
            effective_from=date(2026, 6, 1), code="PKG-NEW",
        )
        contract = _create_contract(client, token)
        assert contract["book_fee"] is None
        assert contract["book_package_version_id"] is None
        assert all(
            l["line_type"] != "BOOKS"
            for l in contract["invoices"][0]["lines"]
        )


class TestS5BookSales:
    def test_book_sale_creates_books_only_invoice(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _seed_group(engine)
        _assign_enrollment_group(engine)
        _seed_product(engine)
        contract = _create_contract(client, token)
        resp = client.post(
            "/finance/book-sales",
            json={
                "enrollment_id": "enr-a",
                "items": [
                    {"product_entity_id": "prod-ent-1",
                     "quantity": 2, "unit_amount": "300.00"},
                    {"product_entity_id": "prod-ent-1",
                     "quantity": 1, "unit_amount": "200.00"},
                ],
            },
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        sale = resp.json()
        assert sale["total_amount"] == "800.00"
        assert sale["contract_id"] == contract["id"]
        assert len(sale["items"]) == 2

        invoice_resp = client.get(
            f"/finance/invoices/{sale['invoice_id']}", headers=_auth(token)
        )
        assert invoice_resp.status_code == 200, invoice_resp.text
        invoice = invoice_resp.json()
        assert invoice["amount"] == "800.00"
        assert invoice["lines"]
        assert {l["line_type"] for l in invoice["lines"]} == {"BOOKS"}

        listed = client.get(
            "/finance/book-sales?enrollment_id=enr-a", headers=_auth(token)
        )
        assert listed.status_code == 200
        assert [s["id"] for s in listed.json()] == [sale["id"]]

    def test_book_sale_requires_active_contract_409(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _seed_group(engine)
        _assign_enrollment_group(engine)
        _seed_product(engine)
        resp = client.post(
            "/finance/book-sales",
            json={
                "enrollment_id": "enr-a",
                "items": [{"product_entity_id": "prod-ent-1",
                           "quantity": 1, "unit_amount": "100.00"}],
            },
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_book_sale_wrong_level_is_422(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _seed_group(engine)
        _assign_enrollment_group(engine)
        _seed_product(engine, level_id="lvl-other")
        _create_contract(client, token)
        resp = client.post(
            "/finance/book-sales",
            json={
                "enrollment_id": "enr-a",
                "items": [{"product_entity_id": "prod-ent-1",
                           "quantity": 1, "unit_amount": "100.00"}],
            },
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_book_sale_zero_total_is_400(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _seed_group(engine)
        _assign_enrollment_group(engine)
        _seed_product(engine)
        _create_contract(client, token)
        resp = client.post(
            "/finance/book-sales",
            json={
                "enrollment_id": "enr-a",
                "items": [{"product_entity_id": "prod-ent-1",
                           "quantity": 1, "unit_amount": "0.00"}],
            },
            headers=_auth(token),
        )
        # A sale is a financial obligation: a zero total is not one, and it
        # would otherwise produce a BOOKS invoice with no components.
        assert resp.status_code == 400, resp.text
        listed = client.get(
            "/finance/book-sales?enrollment_id=enr-a", headers=_auth(token)
        )
        assert listed.status_code == 200
        assert listed.json() == []


class TestS7RefundDetail:
    def _paid_contract(self, client, token, engine) -> tuple[dict, str]:
        _seed_enrollment(engine)
        contract = _create_contract(client, token)
        invoice = contract["invoices"][0]
        pay = client.post(
            f"/finance/invoices/{invoice['id']}/payments",
            json={"amount": "500.00", "method": "CASH"},
            headers=_auth(token),
        )
        assert pay.status_code == 201, pay.text
        return contract, pay.json()["id"]

    def test_refund_records_reason_code_and_actor(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        contract, payment_id = self._paid_contract(client, token, engine)
        invoice_id = contract["invoices"][0]["id"]
        resp = client.post(
            "/finance/refunds",
            json={
                "invoice_id": invoice_id,
                "payment_id": payment_id,
                "amount": "200.00",
                "reason": "Parent withdrew the student",
                "reason_code": "WITHDRAWAL",
                "idempotency_key": "refund-s7-1",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["reason_code"] == "WITHDRAWAL"
        assert body["created_by"]
        assert body["payment_id"] == payment_id

    def test_refund_rejects_unknown_reason_code(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        contract, payment_id = self._paid_contract(client, token, engine)
        resp = client.post(
            "/finance/refunds",
            json={
                "invoice_id": contract["invoices"][0]["id"],
                "payment_id": payment_id,
                "amount": "100.00",
                "reason": "Bad code",
                "reason_code": "NOT_A_CODE",
                "idempotency_key": "refund-s7-2",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text

    def test_refund_cap_is_per_payment(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        contract, payment_id = self._paid_contract(client, token, engine)
        invoice_id = contract["invoices"][0]["id"]
        first = client.post(
            "/finance/refunds",
            json={
                "invoice_id": invoice_id,
                "payment_id": payment_id,
                "amount": "300.00",
                "reason": "Partial withdrawal",
                "idempotency_key": "refund-s7-3",
            },
            headers=_auth(token),
        )
        assert first.status_code == 201, first.text
        over = client.post(
            "/finance/refunds",
            json={
                "invoice_id": invoice_id,
                "payment_id": payment_id,
                "amount": "300.00",
                "reason": "Too much on this payment",
                "idempotency_key": "refund-s7-4",
            },
            headers=_auth(token),
        )
        assert over.status_code == 400, over.text
