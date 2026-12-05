"""ADR-048 (GC-1 = B) — monthly billing cadence API tests.

Covers the S1 slice only: ``monthly_amount`` on contract creation, the
pro-rated first period, ``POST /finance/billing-periods/{period}/invoices``
(idempotency, ``dry_run``, legacy skip, pause skip, no retroactive
billing, tenant isolation, permission gate, path validation), and the
partial unique index ``uq_invoice_period_per_contract``.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.main import app
from app.models.billing import Invoice
from app.models.enrollment import Enrollment, EnrollmentStatus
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


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_finance_monthly.db"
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


def _seed_enrollment(
    engine,
    enrollment_id: str = "enr-a",
    tenant_id: str = SCHOOL_A,
    status: EnrollmentStatus = EnrollmentStatus.ACTIVE,
) -> None:
    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id,
                school_id=tenant_id,
                tenant_id=tenant_id,
                version=1,
                student_id="stu-1",
                subject_id="subj-1",
                program_id="prog-1",
                level_id="lvl-1",
                status=status,
                level_code="L1",
                level_name="Level One",
            )
        )
        session.commit()
    finally:
        session.close()


@pytest.fixture
def admin_ctx(client, test_engine):
    _provision_user(
        test_engine,
        "admin@example.com",
        "password1",
        tenant_id=SCHOOL_A,
        permission_codes=ADMIN_CODES,
    )
    token = _switch(
        client,
        _login(client, "admin@example.com", "password1"),
        SCHOOL_A,
    )
    return client, token, test_engine


def _create_payload(**overrides) -> dict:
    payload = {
        "enrollment_id": "enr-a",
        "currency": "DZD",
        "base_amount": "12000.00",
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


def _create_monthly(client, token, **overrides) -> dict:
    return _create_contract_api(client, token, monthly_amount="1000.00", **overrides)


def _next_period() -> tuple[str, date, date]:
    from app.application.finance.billing_period import month_bounds

    start, _ = month_bounds(date.today())
    if start.month == 12:
        nxt = date(start.year + 1, 1, 1)
    else:
        nxt = date(start.year, start.month + 1, 1)
    end = month_bounds(nxt)[1]
    return f"{nxt:%Y-%m}", nxt, end


def _expected_first_amount(
    monthly: str = "1000.00",
    discount: str = "100.00",
    fee: str = "50.00",
) -> tuple[Decimal, date, date]:
    """Independent recomputation of the pro-rated first invoice."""
    today = date.today()
    start = today.replace(day=1)
    nxt = (
        date(start.year + 1, 1, 1)
        if start.month == 12
        else date(start.year, start.month + 1, 1)
    )
    end = nxt - timedelta(days=1)
    billable_days = (end - today).days + 1
    total_days = (end - start).days + 1
    net = Decimal(monthly) - Decimal(discount)
    prorated = (net * billable_days / total_days).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    amount = max(prorated + Decimal(fee), Decimal("0.00"))
    return amount, start, end


def _issue(client, token, period: str, dry_run: bool | None = None):
    body = {} if dry_run is None else {"dry_run": dry_run}
    return client.post(
        f"/finance/billing-periods/{period}/invoices",
        json=body,
        headers=_auth(token),
    )


def _contract_invoices(client, token, contract_id: str) -> list[dict]:
    resp = client.get(
        f"/finance/contracts/{contract_id}/invoices", headers=_auth(token)
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


class TestCreateMonthlyContract:
    def test_first_invoice_is_the_prorated_current_period(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        body = _create_monthly(client, token)

        # Q7 — base_amount keeps its legacy meaning; the monthly fee is
        # its own explicit field.
        assert Decimal(body["base_amount"]) == Decimal("12000.00")
        assert Decimal(body["monthly_amount"]) == Decimal("1000.00")

        invoice = body["invoices"][0]
        expected, start, end = _expected_first_amount()
        assert invoice["period_start"] == start.isoformat()
        assert invoice["period_end"] == end.isoformat()
        assert Decimal(invoice["amount"]) == expected
        assert Decimal(invoice["balance"]) == expected
        assert invoice["number"] == (
            f"INV-{body['id'][:8].upper()}-{start:%Y%m}"
        )
        by_type = {
            line["line_type"]: Decimal(line["amount"])
            for line in invoice["lines"]
        }
        assert by_type["REGISTRATION"] == Decimal("50.00")
        assert by_type["TUITION"] == expected - Decimal("50.00")
        assert sum(by_type.values()) == expected

    def test_legacy_contract_keeps_one_shot_invoice(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        body = _create_contract_api(client, token)
        assert body["monthly_amount"] is None
        invoice = body["invoices"][0]
        assert Decimal(invoice["amount"]) == Decimal("11950.00")
        assert invoice["period_start"] is None
        assert invoice["period_end"] is None
        assert invoice["number"] == f"INV-{body['id'][:8].upper()}"


class TestIssuePeriodInvoices:
    def test_issues_next_month_without_the_registration_fee(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_monthly(client, token)
        period, start, end = _next_period()

        resp = _issue(client, token, period)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["dry_run"] is False
        assert body["issued"] == 1
        assert body["period_start"] == start.isoformat()
        assert body["period_end"] == end.isoformat()
        invoice = body["invoices"][0]
        # 1000.00 - 100.00 (full period, fee charged once — Q9).
        assert Decimal(invoice["amount"]) == Decimal("900.00")
        assert invoice["period_start"] == start.isoformat()
        assert invoice["period_end"] == end.isoformat()
        assert invoice["number"] == (
            f"INV-{contract['id'][:8].upper()}-{start:%Y%m}"
        )
        expected_due = date.today() + timedelta(days=15)
        assert invoice["due_date"] == expected_due.isoformat()
        # No registration fee on the second period — a single TUITION
        # line carries the whole amount.
        assert [line["line_type"] for line in invoice["lines"]] == [
            "TUITION"
        ]
        assert sum(
            Decimal(line["amount"]) for line in invoice["lines"]
        ) == Decimal("900.00")

        invoices = _contract_invoices(client, token, contract["id"])
        assert len(invoices) == 2

    def test_second_run_is_idempotent(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_monthly(client, token)
        period, _, _ = _next_period()

        first = _issue(client, token, period)
        assert first.status_code == 200, first.text
        assert first.json()["issued"] == 1

        second = _issue(client, token, period)
        assert second.status_code == 200, second.text
        body = second.json()
        assert body["issued"] == 0
        assert body["skipped_existing"] == 1
        assert body["invoices"] == []
        assert len(_contract_invoices(client, token, contract["id"])) == 2

    def test_creation_month_is_never_double_billed(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_monthly(client, token)
        current = f"{date.today():%Y-%m}"

        resp = _issue(client, token, current)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["issued"] == 0
        assert body["skipped_existing"] == 1
        assert len(_contract_invoices(client, token, contract["id"])) == 1

    def test_dry_run_previews_without_writing(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_monthly(client, token)
        period, start, end = _next_period()

        resp = _issue(client, token, period, dry_run=True)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["dry_run"] is True
        assert body["issued"] == 0
        assert body["invoices"] == []
        assert len(body["preview"]) == 1
        preview = body["preview"][0]
        assert Decimal(preview["amount"]) == Decimal("900.00")
        assert preview["period_start"] == start.isoformat()
        assert preview["period_end"] == end.isoformat()
        assert len(_contract_invoices(client, token, contract["id"])) == 1

    def test_legacy_contract_is_never_billed_monthly(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract_api(client, token)
        period, _, _ = _next_period()

        resp = _issue(client, token, period, dry_run=True)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["issued"] == 0
        assert body["preview"] == []
        assert len(_contract_invoices(client, token, contract["id"])) == 1

    def test_paused_enrollment_is_skipped(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_monthly(client, token)
        session = Session(engine)
        try:
            enrollment = session.get(Enrollment, "enr-a")
            assert enrollment is not None
            enrollment.status = EnrollmentStatus.PAUSED
            session.commit()
        finally:
            session.close()
        period, _, _ = _next_period()

        resp = _issue(client, token, period)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["issued"] == 0
        assert body["skipped_not_active"] == 1
        assert len(_contract_invoices(client, token, contract["id"])) == 1

    def test_period_before_the_contract_is_not_billed(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_monthly(client, token)

        resp = _issue(client, token, "2020-01", dry_run=True)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["issued"] == 0
        assert body["preview"] == []
        assert len(_contract_invoices(client, token, contract["id"])) == 1

    @pytest.mark.parametrize("period", ["2026-13", "2026-1", "nope"])
    def test_invalid_period_is_422(self, admin_ctx, period: str) -> None:
        client, token, _ = admin_ctx
        resp = _issue(client, token, period)
        assert resp.status_code == 422, resp.text

    def test_requires_invoice_create(self, client, test_engine) -> None:
        _provision_user(
            test_engine,
            "viewer@example.com",
            "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("finance.contract_view", "finance.invoice_view"),
        )
        token = _switch(
            client,
            _login(client, "viewer@example.com", "password1"),
            SCHOOL_A,
        )
        resp = _issue(client, token, "2026-09")
        assert resp.status_code == 403, resp.text

    def test_tenant_isolation(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _create_monthly(client, token)
        _provision_user(
            engine,
            "admin-b@example.com",
            "password1",
            tenant_id=SCHOOL_B,
            permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "admin-b@example.com", "password1"),
            SCHOOL_B,
        )
        period, _, _ = _next_period()
        resp = _issue(client, token_b, period)
        assert resp.status_code == 200, resp.text
        assert resp.json()["issued"] == 0


class TestPeriodUniqueness:
    def test_duplicate_contract_period_is_rejected_by_the_index(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_monthly(client, token)
        period_start, period_end = _next_period()[1:]

        def row(number: str) -> Invoice:
            return Invoice(
                id=f"dup-{number}",
                school_id=SCHOOL_A,
                contract_id=contract["id"],
                number=number,
                due_date=date.today(),
                amount=Decimal("900.00"),
                balance=Decimal("900.00"),
                status=InvoiceStatus.PENDING,
                created_at=datetime.now(UTC),
                period_start=period_start,
                period_end=period_end,
                tenant_id=SCHOOL_A,
                version=1,
            )

        session = Session(engine)
        try:
            session.add(row("DUP-1"))
            session.commit()
            session.add(row("DUP-2"))
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()
        finally:
            session.close()

    def test_legacy_rows_without_a_period_are_not_restricted(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract_api(client, token)

        def row(number: str) -> Invoice:
            return Invoice(
                id=f"legacy-{number}",
                school_id=SCHOOL_A,
                contract_id=contract["id"],
                number=number,
                due_date=date.today(),
                amount=Decimal("10.00"),
                balance=Decimal("10.00"),
                status=InvoiceStatus.PENDING,
                created_at=datetime.now(UTC),
                tenant_id=SCHOOL_A,
                version=1,
            )

        session = Session(engine)
        try:
            session.add_all([row("LEGACY-1"), row("LEGACY-2")])
            session.commit()
        finally:
            session.close()
