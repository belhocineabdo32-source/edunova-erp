"""ADR-049 / ADR-050 — billing accounts + payment allocation API tests.

Papers the S2+S3 acceptance tests from
``FINANCE-S2-S3-IMPLEMENTATION-AUTHORIZATION-BRIEF-2026-12-05`` §3:

  T-1  XOR: neither anchor / both anchors rejected at the storage boundary
  T-2  an account payment moves NO invoice balance
  T-3  allocations never exceed the derived account credit
  T-4  an allocation never exceeds the invoice balance
  T-5  balance 0 -> PAID + InvoiceSettled (outbox)
  T-6  reversal restores the balance (and never exceeds invoice.amount)
  T-7  non-member / cancelled invoice guards
  T-8  currency mismatch refused
  T-9  close with non-zero derived credit refused; CLOSED is terminal
  T-10 FIFO proposal order (due_date)

T-11 lives in ``tests/infrastructure/finance/test_finance_s2_s3_migration.py``;
T-12 is the unchanged finance suite (run together, no regression).
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import IntegrityError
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
    "finance.billing_account_view",
    "finance.billing_account_create",
    "finance.billing_account_close",
    "finance.payment_allocate",
    "finance.allocation_view",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_finance_accounts_api.db"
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


# ---------------------------------------------------------------------------
# Seed helpers — parents are real rows so SQLite FK enforcement stays ON
# ---------------------------------------------------------------------------


def _seed_org(engine, tenant_id: str) -> None:
    from app.models.curriculum import Curriculum
    from app.models.level import Level
    from app.models.program import Program
    from app.models.school import School
    from app.models.subject import Subject

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    session = Session(engine)
    try:
        session.add_all(
            [
                School(id=tenant_id, name=f"School {suffix}", code=f"SCH-{suffix}"),
                Subject(
                    id=f"subject-{suffix}",
                    school_id=tenant_id,
                    code=f"SUB{suffix.upper()}",
                    name="Math",
                ),
                Program(
                    id=f"program-{suffix}",
                    school_id=tenant_id,
                    code=f"P{suffix.upper()}",
                    name="Program",
                ),
                Curriculum(
                    id=f"curriculum-{suffix}",
                    school_id=tenant_id,
                    tenant_id=tenant_id,
                    version=1,
                    program_id=f"program-{suffix}",
                    code="CUR",
                    name="Default",
                ),
                Level(
                    id=f"level-{suffix}",
                    school_id=tenant_id,
                    curriculum_id=f"curriculum-{suffix}",
                    code=f"L{suffix.upper()}",
                    name="Level One",
                ),
            ]
        )
        session.commit()
    finally:
        session.close()


def _seed_student(engine, student_id: str, tenant_id: str = SCHOOL_A) -> None:
    from app.models.student import Gender, Student

    session = Session(engine)
    try:
        session.add(
            Student(
                id=student_id,
                school_id=tenant_id,
                student_code=f"STU-{student_id}",
                first_name="Test",
                last_name=student_id.upper(),
                gender=Gender.MALE,
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_enrollment(
    engine,
    enrollment_id: str = "enr-a",
    student_id: str = "stu-1",
    tenant_id: str = SCHOOL_A,
) -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id,
                school_id=tenant_id,
                tenant_id=tenant_id,
                version=1,
                student_id=student_id,
                subject_id=f"subject-{suffix}",
                program_id=f"program-{suffix}",
                level_id=f"level-{suffix}",
                status=EnrollmentStatus.ACTIVE,
                level_code="L1",
                level_name="Level One",
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_billing_world(engine, tenant_id: str = SCHOOL_A) -> None:
    _seed_org(engine, tenant_id)
    _seed_student(engine, "stu-1", tenant_id)
    _seed_student(engine, "stu-2", tenant_id)
    _seed_enrollment(engine, "enr-a", "stu-1", tenant_id)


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
        client, _login(client, "admin@example.com", "password1"), SCHOOL_A
    )
    return client, token, test_engine


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------


def _create_contract(
    client, token, enrollment_id: str = "enr-a", due_date: str = "2026-09-01"
) -> dict:
    resp = client.post(
        "/finance/contracts",
        json={
            "enrollment_id": enrollment_id,
            "currency": "DZD",
            "base_amount": "1000.00",
            "discount_amount": "100.00",
            "registration_fee": "50.00",
            "discount_reason": "S2+S3 test discount",
            "due_date": due_date,
        },
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _create_account(
    client,
    token,
    members=("stu-1",),
    label: str = "Family account",
    currency: str = "DZD",
) -> dict:
    resp = client.post(
        "/finance/accounts",
        json={"label": label, "currency": currency, "members": list(members)},
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _record_payment(
    client, token, account_id: str, amount: str = "500.00"
) -> dict:
    resp = client.post(
        f"/finance/accounts/{account_id}/payments",
        json={"amount": amount, "method": "CASH", "reference": "S2S3"},
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _allocate(
    client,
    token,
    account_id: str,
    invoice_id: str,
    amount: str,
    reason: str = "FIFO confirmed",
):
    return client.post(
        f"/finance/accounts/{account_id}/allocations",
        json={
            "invoice_id": invoice_id,
            "amount": amount,
            "reason": reason,
        },
        headers=_auth(token),
    )


def _get_account(client, token, account_id: str) -> dict:
    resp = client.get(
        f"/finance/accounts/{account_id}", headers=_auth(token)
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _get_invoice(client, token, invoice_id: str) -> dict:
    resp = client.get(f"/finance/invoices/{invoice_id}", headers=_auth(token))
    assert resp.status_code == 200, resp.text
    return resp.json()


def _outbox_event_types(engine) -> list[str]:
    with engine.connect() as conn:
        return [
            row[0]
            for row in conn.execute(
                text("SELECT event_type FROM outbox_entries ORDER BY created_at")
            )
        ]


# ---------------------------------------------------------------------------
# E-1..E-4 — account surface + membership + lifecycle
# ---------------------------------------------------------------------------


class TestBillingAccountSurface:
    def test_create_list_and_get_account(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        account = _create_account(client, token, members=("stu-1", "stu-2"))
        assert account["school_id"] == SCHOOL_A
        assert account["status"] == "OPEN"
        assert account["members"] == ["stu-1", "stu-2"]
        assert Decimal(str(account["derived_credit"])) == Decimal("0")

        listed = client.get("/finance/accounts", headers=_auth(token))
        assert listed.status_code == 200, listed.text
        assert [row["id"] for row in listed.json()] == [account["id"]]

        fetched = _get_account(client, token, account["id"])
        assert fetched["id"] == account["id"]

    def test_unknown_member_is_404(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_org(engine, SCHOOL_A)
        resp = client.post(
            "/finance/accounts",
            json={"label": "X", "members": ["ghost"]},
            headers=_auth(token),
        )
        assert resp.status_code == 404, resp.text

    def test_membership_add_and_remove(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        account = _create_account(client, token, members=("stu-1",))

        added = client.post(
            f"/finance/accounts/{account['id']}/members",
            json={"student_id": "stu-2"},
            headers=_auth(token),
        )
        assert added.status_code == 200, added.text
        assert added.json()["members"] == ["stu-1", "stu-2"]

        removed = client.delete(
            f"/finance/accounts/{account['id']}/members/stu-2",
            headers=_auth(token),
        )
        assert removed.status_code == 200, removed.text
        assert removed.json()["members"] == ["stu-1"]

    def test_account_endpoints_require_permission(self, client, test_engine):
        unauthenticated = client.get("/finance/accounts")
        assert unauthenticated.status_code == 401, unauthenticated.text

        _provision_user(
            test_engine,
            "viewer@example.com",
            "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("students.view",),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A
        )
        denied = client.get("/finance/accounts", headers=_auth(token))
        assert denied.status_code == 403, denied.text

    def test_cross_tenant_account_is_403(self, client, test_engine) -> None:
        _seed_billing_world(test_engine, SCHOOL_A)
        _seed_org(test_engine, SCHOOL_B)
        _provision_user(
            test_engine,
            "admin@example.com",
            "password1",
            tenant_id=SCHOOL_A,
            permission_codes=ADMIN_CODES,
        )
        token_a = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A
        )
        account = _create_account(client, token_a, members=("stu-1",))

        _provision_user(
            test_engine,
            "tenantb@example.com",
            "password1",
            tenant_id=SCHOOL_B,
            permission_codes=ADMIN_CODES,
        )
        token_b = _switch(
            client,
            _login(client, "tenantb@example.com", "password1"),
            SCHOOL_B,
        )
        resp = client.get(
            f"/finance/accounts/{account['id']}", headers=_auth(token_b)
        )
        assert resp.status_code == 403, resp.text


# ---------------------------------------------------------------------------
# T-1 — XOR storage invariant
# ---------------------------------------------------------------------------


class TestPaymentAnchorXor:
    def _insert_payment(self, engine, invoice_id, account_id) -> None:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO payments ("
                    "id, school_id, invoice_id, billing_account_id, amount, "
                    "method, reference, paid_at, tenant_id, version"
                    ") VALUES ("
                    ":id, :school, :invoice, :account, 10.00, 'CASH', NULL, "
                    ":paid_at, :school, 1)"
                ),
                {
                    "id": "pay-xor",
                    "school": SCHOOL_A,
                    "invoice": invoice_id,
                    "account": account_id,
                    "paid_at": "2026-09-01 00:00:00",
                },
            )

    def test_neither_anchor_is_rejected(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        _create_account(client, token)
        with pytest.raises(IntegrityError):
            self._insert_payment(engine, None, None)

    def test_both_anchors_are_rejected(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)
        account = _create_account(client, token)
        invoice_id = contract["invoices"][0]["id"]
        with pytest.raises(IntegrityError):
            self._insert_payment(engine, invoice_id, account["id"])


# ---------------------------------------------------------------------------
# T-2 — account payment does not move AR
# ---------------------------------------------------------------------------


class TestAccountPaymentIsolation:
    def test_account_payment_leaves_invoice_untouched(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        account = _create_account(client, token)

        payment = _record_payment(client, token, account["id"], "500.00")
        assert payment["invoice_id"] is None
        assert payment["billing_account_id"] == account["id"]

        invoice = _get_invoice(client, token, invoice_id)
        assert invoice["status"] == "PENDING"
        assert Decimal(invoice["balance"]) == Decimal("950.00")

        account_after = _get_account(client, token, account["id"])
        assert Decimal(str(account_after["derived_credit"])) == Decimal("500")


# ---------------------------------------------------------------------------
# T-3 / T-4 — credit and invoice-balance ceilings
# ---------------------------------------------------------------------------


class TestAllocationCeilings:
    def test_over_credit_is_400(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        account = _create_account(client, token)
        _record_payment(client, token, account["id"], "100.00")

        over = _allocate(client, token, account["id"], invoice_id, "150.00")
        assert over.status_code == 400, over.text

        ok = _allocate(client, token, account["id"], invoice_id, "100.00")
        assert ok.status_code == 201, ok.text

    def test_over_invoice_balance_is_400(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        account = _create_account(client, token)
        _record_payment(client, token, account["id"], "2000.00")

        over = _allocate(client, token, account["id"], invoice_id, "1000.00")
        assert over.status_code == 400, over.text

        exact = _allocate(client, token, account["id"], invoice_id, "950.00")
        assert exact.status_code == 201, exact.text


# ---------------------------------------------------------------------------
# T-5 / T-6 — settlement, events, reversal
# ---------------------------------------------------------------------------


class TestSettlementAndReversal:
    def test_full_allocation_settles_and_emits_events(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        account = _create_account(client, token)
        _record_payment(client, token, account["id"], "950.00")

        allocation = _allocate(
            client, token, account["id"], invoice_id, "950.00"
        )
        assert allocation.status_code == 201, allocation.text
        assert allocation.json()["reversal_of_id"] is None

        invoice = _get_invoice(client, token, invoice_id)
        assert invoice["status"] == "PAID"
        assert Decimal(invoice["balance"]) == Decimal("0")

        events = _outbox_event_types(engine)
        assert "PaymentAllocated" in events
        assert "InvoiceSettled" in events

        account_after = _get_account(client, token, account["id"])
        assert Decimal(str(account_after["derived_credit"])) == Decimal("0")

    def test_reversal_restores_balance_and_is_idempotent(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        account = _create_account(client, token)
        _record_payment(client, token, account["id"], "950.00")
        allocation = _allocate(
            client, token, account["id"], invoice_id, "950.00"
        ).json()

        reversal = client.post(
            f"/finance/allocations/{allocation['id']}/reverse",
            json={"reason": "mistake"},
            headers=_auth(token),
        )
        assert reversal.status_code == 200, reversal.text
        assert reversal.json()["reversal_of_id"] == allocation["id"]

        invoice = _get_invoice(client, token, invoice_id)
        assert invoice["status"] == "PENDING"
        assert Decimal(invoice["balance"]) == Decimal("950.00")

        # The original is never edited; a second reversal is refused.
        again = client.post(
            f"/finance/allocations/{allocation['id']}/reverse",
            json={"reason": "again"},
            headers=_auth(token),
        )
        assert again.status_code == 409, again.text

        account_after = _get_account(client, token, account["id"])
        assert Decimal(str(account_after["derived_credit"])) == Decimal("950")

        listed = client.get(
            f"/finance/accounts/{account['id']}/allocations",
            headers=_auth(token),
        )
        assert listed.status_code == 200, listed.text
        assert len(listed.json()) == 2


# ---------------------------------------------------------------------------
# T-7 / T-8 — guards
# ---------------------------------------------------------------------------


class TestAllocationGuards:
    def test_non_member_is_refused(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)  # enrollment -> stu-1
        invoice_id = contract["invoices"][0]["id"]
        account = _create_account(client, token, members=("stu-2",))
        _record_payment(client, token, account["id"], "100.00")

        resp = _allocate(client, token, account["id"], invoice_id, "100.00")
        assert resp.status_code == 400, resp.text

    def test_cancelled_invoice_is_refused(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        account = _create_account(client, token)
        _record_payment(client, token, account["id"], "100.00")

        with engine.begin() as conn:
            conn.execute(
                text("UPDATE invoices SET status = 'CANCELLED' WHERE id = :id"),
                {"id": invoice_id},
            )

        resp = _allocate(client, token, account["id"], invoice_id, "100.00")
        assert resp.status_code == 409, resp.text

    def test_currency_mismatch_is_refused(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)  # DZD
        invoice_id = contract["invoices"][0]["id"]
        account = _create_account(client, token, currency="USD")
        _record_payment(client, token, account["id"], "100.00")

        resp = _allocate(client, token, account["id"], invoice_id, "100.00")
        assert resp.status_code == 400, resp.text

    def test_unknown_invoice_in_another_tenant_is_404(self, admin_ctx):
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        account = _create_account(client, token)
        _record_payment(client, token, account["id"], "100.00")
        resp = _allocate(client, token, account["id"], "no-such-invoice", "10")
        assert resp.status_code == 404, resp.text


# ---------------------------------------------------------------------------
# T-9 — close is terminal and requires zero derived credit
# ---------------------------------------------------------------------------


class TestCloseLifecycle:
    def test_close_refused_while_credit_remains(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        account = _create_account(client, token)
        _record_payment(client, token, account["id"], "100.00")

        refused = client.post(
            f"/finance/accounts/{account['id']}/close", headers=_auth(token)
        )
        assert refused.status_code == 409, refused.text

    def test_close_then_terminal(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        account = _create_account(client, token)
        _record_payment(client, token, account["id"], "100.00")
        _allocate(client, token, account["id"], invoice_id, "100.00")

        closed = client.post(
            f"/finance/accounts/{account['id']}/close", headers=_auth(token)
        )
        assert closed.status_code == 200, closed.text
        assert closed.json()["status"] == "CLOSED"

        again = client.post(
            f"/finance/accounts/{account['id']}/close", headers=_auth(token)
        )
        assert again.status_code == 409, again.text

        payment = client.post(
            f"/finance/accounts/{account['id']}/payments",
            json={"amount": "10.00", "method": "CASH"},
            headers=_auth(token),
        )
        assert payment.status_code == 409, payment.text

        member = client.post(
            f"/finance/accounts/{account['id']}/members",
            json={"student_id": "stu-2"},
            headers=_auth(token),
        )
        assert member.status_code == 409, member.text

        allocation = _allocate(
            client, token, account["id"], invoice_id, "10.00"
        )
        assert allocation.status_code == 409, allocation.text


# ---------------------------------------------------------------------------
# T-10 — FIFO proposal order
# ---------------------------------------------------------------------------


class TestAllocationProposal:
    def test_fifo_orders_by_due_date(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_billing_world(engine)
        _seed_enrollment(engine, "enr-late", "stu-1")
        _create_contract(client, token, "enr-a", due_date="2026-10-01")
        _create_contract(client, token, "enr-late", due_date="2026-03-01")

        account = _create_account(client, token)
        _record_payment(client, token, account["id"], "1200.00")

        resp = client.get(
            f"/finance/accounts/{account['id']}/allocation-proposal",
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        proposal = resp.json()
        assert Decimal(str(proposal["available_credit"])) == Decimal("1200")
        assert [line["due_date"] for line in proposal["lines"]] == [
            "2026-03-01",
            "2026-10-01",
        ]
        assert Decimal(str(proposal["lines"][0]["proposed_amount"])) == Decimal(
            "950"
        )
        assert Decimal(str(proposal["lines"][1]["proposed_amount"])) == Decimal(
            "250"
        )
        assert Decimal(str(proposal["remaining_credit"])) == Decimal("0")

        # Read-only: nothing was persisted.
        listed = client.get(
            f"/finance/accounts/{account['id']}/allocations",
            headers=_auth(token),
        )
        assert listed.json() == []
