"""ACT-11 — GET /finance/student-accounts (server-side aggregate).

The endpoint moves the Student Accounts money roll-up from a client-side
join to SQL. These tests pin the two things that matter about that move:

  1. the figures are IDENTICAL to the client join they replace, and
  2. the aggregate computes nothing the certified chain does not already
     support.

(2) is the reason the act needed an engineering authorization at all — an
aggregate is the natural place for an unratified Finance rule to appear.
The prohibitions being enforced here are recorded in
``verification/ACT_11_ENGINEERING_AUTHORIZATION_STUDENT_ACCOUNT_AGGREGATE.md``
§3: no overdue/ageing/outstanding/delinquency figure (GD-1, GOV-04), no
derived financial status, no grain above the contract (OD-8), no write.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.infrastructure.persistence.finance.finance_tables import invoices_table
from app.main import app
from tests.api.business.test_finance_api import (
    ADMIN_CODES,
    SCHOOL_A,
    SCHOOL_B,
    _auth,
    _create_payload,
    _seed_enrollment,
)
from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)

ACCOUNTS_URL = "/finance/student-accounts"

# A principal who may read contracts and payments but NOT invoices. The
# aggregate's paid/remaining figures are invoice-derived, so this is the
# principal the permission test turns on.
NO_INVOICE_VIEW_CODES = ("finance.contract_view", "finance.payment_view")


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_finance_accounts.db"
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
        test_engine, "acct-admin@example.com", "password1",
        tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
    )
    token = _switch(
        client,
        _login(client, "acct-admin@example.com", "password1"),
        SCHOOL_A,
    )
    return client, token, test_engine


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _create_contract(client, token, **overrides) -> dict:
    resp = client.post(
        "/finance/contracts",
        json=_create_payload(**overrides),
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _pay(client, token, invoice_id: str, amount: str) -> dict:
    resp = client.post(
        f"/finance/invoices/{invoice_id}/payments",
        json={"amount": amount, "method": "CASH"},
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _accounts(client, token) -> list[dict]:
    resp = client.get(ACCOUNTS_URL, headers=_auth(token))
    assert resp.status_code == 200, resp.text
    return resp.json()


def _by_contract(rows: list[dict]) -> dict[str, dict]:
    return {row["contract_id"]: row for row in rows}


def _d(value) -> Decimal:
    return Decimal(str(value))


def _client_join(contract: dict) -> tuple[Decimal, Decimal, Decimal]:
    """The arithmetic ``financeFormat.ts`` performed on the client, before
    ACT-11 moved it into SQL: contractTotal / contractPaid /
    contractRemaining. Re-implemented here so the aggregate is asserted
    against the join it replaced, not against hand-copied numbers."""
    total = (
        _d(contract["base_amount"])
        - _d(contract["discount_amount"])
        + _d(contract["registration_fee"])
    )
    invoices = contract.get("invoices") or []
    remaining = sum(
        (_d(inv["balance"]) for inv in invoices), Decimal("0")
    )
    paid = sum(
        (
            max(Decimal("0"), _d(inv["amount"]) - _d(inv["balance"]))
            for inv in invoices
        ),
        Decimal("0"),
    )
    return total, paid, remaining


def _seed_extra_invoice(
    engine,
    contract_id: str,
    number: str,
    amount: str,
    balance: str,
    tenant_id: str = SCHOOL_A,
    age_days: int = 30,
) -> str:
    """A second invoice on one contract. CreateContract issues exactly one,
    so multi-invoice aggregation has to be seeded directly. Deliberately
    OLDER than the issued invoice, so the payment anchor stays the most
    recent one."""
    invoice_id = f"inv-{number.lower()}"
    created_at = datetime.now(timezone.utc) - timedelta(days=age_days)
    with engine.begin() as conn:
        conn.execute(
            invoices_table.insert().values(
                id=invoice_id,
                school_id=tenant_id,
                tenant_id=tenant_id,
                contract_id=contract_id,
                number=number,
                due_date=created_at.date(),
                amount=Decimal(amount),
                balance=Decimal(balance),
                status="PARTIALLY_PAID",
                created_at=created_at,
                version=1,
            )
        )
    return invoice_id


def _snapshot(engine) -> dict[str, list[tuple]]:
    with engine.connect() as conn:
        return {
            table: [
                tuple(row)
                for row in conn.execute(
                    text(f"SELECT * FROM {table} ORDER BY id")
                )
            ]
            for table in ("financial_contracts", "invoices", "payments")
        }


# ---------------------------------------------------------------------------
# 1. The figures
# ---------------------------------------------------------------------------


class TestAggregateMatchesTheClientJoin:
    def test_totals_over_known_rows(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract(client, token)
        # base 1000 - discount 100 + fee 50 = 950, invoiced in full.
        _pay(client, token, contract["invoices"][0]["id"], "400.00")

        row = _accounts(client, token)[0]
        assert row["contract_id"] == contract["id"]
        assert _d(row["total_amount"]) == Decimal("950.00")
        assert _d(row["paid_amount"]) == Decimal("400.00")
        assert _d(row["remaining_amount"]) == Decimal("550.00")

    def test_matches_the_client_join_exactly(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract(client, token)
        _pay(client, token, contract["invoices"][0]["id"], "125.00")
        # A second invoice, so the sums are real sums and not a single
        # row wearing an aggregate's clothes.
        _seed_extra_invoice(
            engine, contract["id"], "INV-EXTRA", "200.00", "50.00"
        )

        listed = client.get(
            "/finance/contracts", headers=_auth(token)
        ).json()
        expected = {c["id"]: _client_join(c) for c in listed}

        for row in _accounts(client, token):
            total, paid, remaining = expected[row["contract_id"]]
            assert _d(row["total_amount"]) == total
            assert _d(row["paid_amount"]) == paid
            assert _d(row["remaining_amount"]) == remaining
        assert expected[contract["id"]][2] == Decimal("875.00")

    def test_contract_without_invoices_reports_zero(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract(client, token)
        with engine.begin() as conn:
            conn.execute(
                text("DELETE FROM invoices WHERE contract_id = :c"),
                {"c": contract["id"]},
            )

        row = _accounts(client, token)[0]
        # The contract price still stands - it lives on the contract row.
        # Nothing has been invoiced, so nothing is paid or outstanding,
        # and there is no invoice to record a payment against.
        assert _d(row["total_amount"]) == Decimal("950.00")
        assert _d(row["paid_amount"]) == Decimal("0")
        assert _d(row["remaining_amount"]) == Decimal("0")
        assert row["invoice_id"] is None
        assert row["invoice_balance"] is None

    def test_monthly_contract_total_is_the_sum_of_issued_invoices(
        self, admin_ctx
    ) -> None:
        """ADR-048: a monthly contract has no single contract total. The
        account total is what has actually been invoiced, not the legacy
        ``base - discount + fee`` contract price."""
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract(client, token, monthly_amount="3000.00")
        issued = contract["invoices"]
        assert len(issued) == 1
        issued_total = sum(
            (_d(inv["amount"]) for inv in issued), Decimal("0")
        )

        row = _accounts(client, token)[0]
        assert _d(row["total_amount"]) == issued_total
        assert _d(row["remaining_amount"]) == issued_total
        # The legacy formula would have produced 1000 - 100 + 50 = 950.
        assert issued_total != Decimal("950.00")

    def test_payment_anchor_is_the_contract_invoice(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract(client, token)
        issued = contract["invoices"][0]
        _pay(client, token, issued["id"], "50.00")
        _seed_extra_invoice(
            engine, contract["id"], "INV-OLD", "10.00", "10.00"
        )

        row = _accounts(client, token)[0]
        assert row["invoice_id"] == issued["id"]
        assert _d(row["invoice_balance"]) == Decimal("900.00")

    def test_two_contracts_for_one_student_are_never_merged(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        # Both enrollments belong to the same student (stu-1).
        _seed_enrollment(engine, enrollment_id="enr-a")
        _seed_enrollment(engine, enrollment_id="enr-a2")
        first = _create_contract(client, token, enrollment_id="enr-a")
        second = _create_contract(
            client, token, enrollment_id="enr-a2",
            base_amount="500.00", discount_amount="0.00",
            registration_fee="0.00",
        )
        _pay(client, token, first["invoices"][0]["id"], "950.00")

        rows = _by_contract(_accounts(client, token))
        assert len(rows) == 2
        # The obligation belongs to the enrollment (F-2), so each contract
        # keeps its own figures. A single merged 1,450 DA row would be a
        # grain this act is forbidden to introduce (OD-8).
        assert _d(rows[first["id"]]["remaining_amount"]) == Decimal("0")
        assert _d(rows[first["id"]]["paid_amount"]) == Decimal("950.00")
        assert _d(rows[second["id"]]["remaining_amount"]) == Decimal("500.00")
        assert _d(rows[second["id"]]["paid_amount"]) == Decimal("0")
        assert {r["enrollment_id"] for r in rows.values()} == {
            "enr-a", "enr-a2",
        }

    def test_empty_tenant_returns_an_empty_list(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        assert _accounts(client, token) == []


# ---------------------------------------------------------------------------
# 2. What the aggregate must NOT compute
# ---------------------------------------------------------------------------


class TestAggregateComputesNothingBlocked:
    EXPECTED_KEYS = {
        "contract_id",
        "school_id",
        "enrollment_id",
        "currency",
        "contract_status",
        "total_amount",
        "paid_amount",
        "remaining_amount",
        "invoice_id",
        "invoice_balance",
        "created_at",
    }

    def test_response_carries_exactly_the_authorized_fields(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _create_contract(client, token)
        row = _accounts(client, token)[0]
        assert set(row) == self.EXPECTED_KEYS

    def test_no_due_date_and_nothing_derived_from_one(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _create_contract(client, token)
        body = client.get(ACCOUNTS_URL, headers=_auth(token)).text.lower()
        # GD-1 (GOV-04) leaves billing cadence open. Every figure below is
        # named in Product Truth Tier 1 as blocked behind it; ``due_date``
        # is not even selected by the query, so none of them can be
        # assembled downstream from this response either.
        for blocked in (
            "due_date", "overdue", "aging", "ageing", "outstanding",
            "delinquen", "reminder", "pro_rat", "installment",
            "line_item", "payer", "guardian", "sibling", "family",
        ):
            assert blocked not in body, blocked

    def test_no_derived_financial_status(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _create_contract(client, token)
        row = _accounts(client, token)[0]
        # UNPAID / PARTIALLY_PAID / PAID is a client presentation
        # derivation. The only status here is the contract's own ratified
        # lifecycle token (ADR-035 §5).
        assert row["contract_status"] == "ACTIVE"
        assert not any(
            key for key in row
            if "financial_status" in key or key == "status"
        )
        assert "UNPAID" not in str(row.values())

    def test_school_id_mirrors_the_tenant_and_no_version_leaks(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        _create_contract(client, token)
        row = _accounts(client, token)[0]
        assert row["school_id"] == SCHOOL_A
        assert "version" not in row


# ---------------------------------------------------------------------------
# 3. Read-only
# ---------------------------------------------------------------------------


class TestAggregateIsReadOnly:
    def test_reading_the_aggregate_writes_nothing(self, admin_ctx) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract(client, token)
        _pay(client, token, contract["invoices"][0]["id"], "100.00")

        before = _snapshot(engine)
        for _ in range(3):
            _accounts(client, token)
        assert _snapshot(engine) == before

    def test_the_route_offers_no_write_method(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        methods = set(
            app.openapi()["paths"][ACCOUNTS_URL].keys()
        )
        assert methods == {"get"}
        for verb in ("post", "put", "patch", "delete"):
            resp = getattr(client, verb)(
                ACCOUNTS_URL, headers=_auth(token)
            )
            assert resp.status_code == 405, (verb, resp.text)


# ---------------------------------------------------------------------------
# 4. Authorization — no figure the caller could not already assemble
# ---------------------------------------------------------------------------


class TestAggregateAuthorization:
    def test_requires_authentication(self, client) -> None:
        assert client.get(ACCOUNTS_URL).status_code == 401

    def test_requires_contract_view(self, client, test_engine) -> None:
        _provision_user(
            test_engine, "nofin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("attendance.view",),
        )
        token = _switch(
            client,
            _login(client, "nofin@example.com", "password1"),
            SCHOOL_A,
        )
        assert client.get(
            ACCOUNTS_URL, headers=_auth(token)
        ).status_code == 403

    def test_invoice_derived_figures_require_invoice_view(
        self, client, test_engine
    ) -> None:
        # The aggregate's paid and remaining figures are invoice-derived.
        # A principal who may not read invoice rows may not obtain them
        # in summed form either (ADR-035 §10).
        _provision_user(
            test_engine, "nocontractinv@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=NO_INVOICE_VIEW_CODES,
        )
        token = _switch(
            client,
            _login(client, "nocontractinv@example.com", "password1"),
            SCHOOL_A,
        )
        assert client.get(
            ACCOUNTS_URL, headers=_auth(token)
        ).status_code == 403

    def test_a_full_finance_viewer_is_allowed(
        self, client, test_engine
    ) -> None:
        _provision_user(
            test_engine, "finviewer@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(
                "finance.contract_view", "finance.invoice_view",
            ),
        )
        token = _switch(
            client,
            _login(client, "finviewer@example.com", "password1"),
            SCHOOL_A,
        )
        assert client.get(
            ACCOUNTS_URL, headers=_auth(token)
        ).status_code == 200


# ---------------------------------------------------------------------------
# 5. Tenant isolation
# ---------------------------------------------------------------------------


class TestAggregateTenantIsolation:
    def test_each_tenant_sees_only_its_own_accounts(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        mine = _create_contract(client, token)

        _provision_user(
            engine, "other-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other = _switch(
            client,
            _login(client, "other-b@example.com", "password1"),
            SCHOOL_B,
        )
        _seed_enrollment(engine, enrollment_id="enr-b", tenant_id=SCHOOL_B)
        theirs = _create_contract(
            client, other, enrollment_id="enr-b",
            base_amount="700.00", discount_amount="0.00",
            registration_fee="0.00",
        )

        mine_rows = _by_contract(_accounts(client, token))
        their_rows = _by_contract(_accounts(client, other))
        assert set(mine_rows) == {mine["id"]}
        assert set(their_rows) == {theirs["id"]}
        # No total spans the boundary: each tenant's figures reflect only
        # its own rows (ADR-027).
        assert _d(mine_rows[mine["id"]]["total_amount"]) == Decimal("950.00")
        assert _d(
            their_rows[theirs["id"]]["total_amount"]
        ) == Decimal("700.00")
        assert mine_rows[mine["id"]]["school_id"] == SCHOOL_A
        assert their_rows[theirs["id"]]["school_id"] == SCHOOL_B


# ---------------------------------------------------------------------------
# 6. OVERPAID is unreachable — the branch ACT-11 deletes on the client
# ---------------------------------------------------------------------------


class TestOverpaidIsUnreachable:
    def test_a_payment_above_the_balance_is_refused(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        resp = client.post(
            f"/finance/invoices/{invoice_id}/payments",
            json={"amount": "950.01", "method": "CASH"},
            headers=_auth(token),
        )
        # F-4: amount <= balance. Overpayment is impossible, which is why
        # the client-derived OVERPAID status this act deletes was a dead
        # branch and not a missing feature.
        assert resp.status_code == 400, resp.text
        row = _accounts(client, token)[0]
        assert _d(row["remaining_amount"]) == Decimal("950.00")

    def test_paying_in_full_lands_exactly_on_zero(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        _pay(client, token, invoice_id, "600.00")
        _pay(client, token, invoice_id, "350.00")

        row = _accounts(client, token)[0]
        assert _d(row["remaining_amount"]) == Decimal("0")
        assert _d(row["paid_amount"]) == Decimal("950.00")
        # Never negative, at any point in a reachable payment history.
        assert _d(row["remaining_amount"]) >= Decimal("0")

    def test_a_further_payment_on_a_settled_invoice_is_refused(
        self, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        _seed_enrollment(engine)
        contract = _create_contract(client, token)
        invoice_id = contract["invoices"][0]["id"]
        _pay(client, token, invoice_id, "950.00")
        resp = client.post(
            f"/finance/invoices/{invoice_id}/payments",
            json={"amount": "1.00", "method": "CASH"},
            headers=_auth(token),
        )
        assert resp.status_code == 400, resp.text
        row = _accounts(client, token)[0]
        assert _d(row["remaining_amount"]) == Decimal("0")
