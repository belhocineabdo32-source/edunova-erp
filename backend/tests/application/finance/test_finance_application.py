"""BCMP-008 (Finance BC) — application-layer tests (ADR-035 §5/§6).

Covers: the ratified command surface (CreateContract / CancelContract /
RecordPayment), the enrollment reference validator (ADR-035 §6 — same-
tenant parity 404), the one-contract-per-enrollment invariant (409 —
legacy ContractAlreadyExistsException parity), the delete guard on
cancel (recorded payments -> 409; BCMP-014/ADR-040 §10 amendment — the
guard is conditionalized: refund records covering all payments allow
cancel, and the CancelContractHandler now receives the refunds
repository), the payment-balance invariant (overpayment -> 400 —
legacy PaymentAmountException parity), post-commit event publication
(ContractCreated/InvoiceIssued/PaymentRecorded/InvoiceSettled/
ContractCancelled), tenant parity guards (cross-tenant reads/writes ->
404), and the ratified queries. The BCMP-014 refund surface lives in
test_refund_application.py.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from app.application.finance.commands import (
    CancelContractCommand,
    CreateContractCommand,
    RecordPaymentCommand,
)
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.finance.handlers import (
    CancelContractHandler,
    CreateContractHandler,
    GetContractByEnrollmentHandler,
    GetContractByIdHandler,
    GetInvoiceByIdHandler,
    ListContractsHandler,
    ListInvoicesByContractHandler,
    ListInvoicesHandler,
    ListPaymentsByInvoiceHandler,
    RecordPaymentHandler,
    _FinanceReferenceValidator,
)
from app.application.finance.queries import (
    GetContractByEnrollmentQuery,
    GetContractByIdQuery,
    GetInvoiceByIdQuery,
    ListContractsQuery,
    ListInvoicesByContractQuery,
    ListInvoicesQuery,
    ListPaymentsByInvoiceQuery,
)
from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.entities.payment import Payment
from app.domains.finance.entities.refund import Refund
from app.domains.finance.identifiers import (
    FinancialContractId,
    InvoiceId,
    PaymentId,
    RefundId,
)
from app.domains.finance.repositories import (
    FinancialContractRepository,
    InvoiceRepository,
    PaymentRepository,
    RefundRepository,
)
from app.domains.finance.value_objects.invoice_line_type import InvoiceLineType

TENANT_A = "school-a"
TENANT_B = "school-b"


class _FakeContractRepo(FinancialContractRepository):
    def __init__(self) -> None:
        self._rows: dict[str, FinancialContract] = {}

    def get_by_id(self, id: FinancialContractId):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id: FinancialContractId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str):
        return [
            c for c in self._rows.values() if c.tenant_id == tenant_id
        ]

    def find_by_enrollment(self, tenant_id: str, enrollment_id: str):
        for c in self._rows.values():
            if c.tenant_id == tenant_id and c.enrollment_id == enrollment_id:
                return c
        return None

    def add(self, contract: FinancialContract) -> None:
        self._rows[str(contract.id)] = contract

    def update(self, contract: FinancialContract) -> None:
        self._rows[str(contract.id)] = contract

    def set_scope(self, tenant_id: str | None) -> None:
        self._scope = tenant_id or ""


class _FakeInvoiceRepo(InvoiceRepository):
    def __init__(self) -> None:
        self._rows: dict[str, Invoice] = {}

    def get_by_id(self, id: InvoiceId):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id: InvoiceId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str):
        return [i for i in self._rows.values() if i.tenant_id == tenant_id]

    def list_by_contract(self, tenant_id: str, contract_id: str):
        return [
            i
            for i in self._rows.values()
            if i.tenant_id == tenant_id and i.contract_id == contract_id
        ]

    def find_by_contract_period(
        self, tenant_id: str, contract_id: str, period_start
    ):
        for i in self._rows.values():
            if (
                i.tenant_id == tenant_id
                and i.contract_id == contract_id
                and i.period_start == period_start
            ):
                return i
        return None

    def add(self, invoice: Invoice) -> None:
        self._rows[str(invoice.id)] = invoice

    def update(self, invoice: Invoice) -> None:
        self._rows[str(invoice.id)] = invoice

    def set_scope(self, tenant_id: str | None) -> None:
        self._scope = tenant_id or ""


class _FakePaymentRepo(PaymentRepository):
    def __init__(self) -> None:
        self._rows: dict[str, Payment] = {}

    def get_by_id(self, id: PaymentId):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id: PaymentId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_invoice(self, tenant_id: str, invoice_id: str):
        return [
            p
            for p in self._rows.values()
            if p.tenant_id == tenant_id and p.invoice_id == invoice_id
        ]

    def add(self, payment: Payment) -> None:
        self._rows[str(payment.id)] = payment

    def set_scope(self, tenant_id: str | None) -> None:
        self._scope = tenant_id or ""


class _FakeRefundRepo(RefundRepository):
    def __init__(self) -> None:
        self._rows: dict[str, Refund] = {}

    def get_by_id(self, id: RefundId):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id: RefundId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_invoice(self, tenant_id: str, invoice_id: str):
        return [
            r
            for r in self._rows.values()
            if r.tenant_id == tenant_id and r.invoice_id == invoice_id
        ]

    def list_by_contract(self, tenant_id: str, contract_id: str):
        return [
            r
            for r in self._rows.values()
            if r.tenant_id == tenant_id and r.contract_id == contract_id
        ]

    def find_by_idempotency_key(self, tenant_id: str, idempotency_key: str):
        for r in self._rows.values():
            if (
                r.tenant_id == tenant_id
                and r.idempotency_key == idempotency_key
            ):
                return r
        return None

    def add(self, refund: Refund) -> None:
        self._rows[str(refund.id)] = refund

    def set_scope(self, tenant_id: str | None) -> None:
        self._scope = tenant_id or ""


class _FakeUoW:
    committed = False

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        pass


class _FakePublisher:
    def __init__(self) -> None:
        self.published: list = []

    def publish(self, event) -> None:
        self.published.append(event)

    def publish_many(self, events: list) -> None:
        self.published.extend(events)


class _FakeEnrollment:
    def __init__(self, id_: str, school_id: str) -> None:
        self.id = id_
        self.school_id = school_id


class _FakeEnrollmentRepo:
    def __init__(self, rows: dict[str, _FakeEnrollment]) -> None:
        self._rows = rows

    def get_by_id(self, enrollment_id: str):
        return self._rows.get(enrollment_id)


def _handler_context(repos: dict):
    return {
        "contracts": repos["contracts"],
        "invoices": repos["invoices"],
        "payments": repos["payments"],
        "refunds": repos["refunds"],
        "uow": repos["uow"],
        "publisher": repos["publisher"],
        "validator": _FinanceReferenceValidator(repos["enrollments"]),
    }


def _make_ctx(enrollments: dict[str, _FakeEnrollment] | None = None) -> dict:
    enrollments = enrollments or {
        "enr-a": _FakeEnrollment("enr-a", TENANT_A),
        "enr-b": _FakeEnrollment("enr-b", TENANT_B),
    }
    contracts = _FakeContractRepo()
    invoices = _FakeInvoiceRepo()
    payments = _FakePaymentRepo()
    refunds = _FakeRefundRepo()
    contracts.set_scope(TENANT_A)
    invoices.set_scope(TENANT_A)
    payments.set_scope(TENANT_A)
    refunds.set_scope(TENANT_A)
    return _handler_context(
        {
            "contracts": contracts,
            "invoices": invoices,
            "payments": payments,
            "refunds": refunds,
            "uow": _FakeUoW(),
            "publisher": _FakePublisher(),
            "enrollments": _FakeEnrollmentRepo(enrollments),
        }
    )


def _create_command(**kw) -> CreateContractCommand:
    base = dict(
        tenant_id=TENANT_A,
        enrollment_id="enr-a",
        currency="DZD",
        base_amount=Decimal("1000.00"),
        discount_amount=Decimal("100.00"),
        registration_fee=Decimal("50.00"),
        due_date=date(2026, 9, 1),
        discount_reason="P2 test discount",
    )
    base.update(kw)
    return CreateContractCommand(**base)


@pytest.fixture
def ctx() -> dict:
    return _make_ctx()


class TestCreateContract:
    def test_happy_path_creates_contract_and_invoice(self, ctx) -> None:
        result = CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        assert result.is_failure is False
        contract = result.unwrap()
        assert contract.enrollment_id == "enr-a"
        assert contract.status.value == "ACTIVE"
        assert len(contract.invoices) == 1
        invoice = contract.invoices[0]
        assert invoice.number == f"INV-{contract.id[:8].upper()}"
        assert invoice.amount == Decimal("950.00")
        assert invoice.balance == Decimal("950.00")
        assert invoice.status.value == "PENDING"
        assert ctx["uow"].committed is True
        events = ctx["publisher"].published
        event_names = {type(e).__name__ for e in events}
        assert event_names == {"ContractCreated", "InvoiceIssued"}
        assert all(
            getattr(e, "tenant_id", None) == TENANT_A for e in events
        )

    def test_legacy_invoice_has_tuition_and_registration_lines(
        self, ctx
    ) -> None:
        result = CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        assert result.is_failure is False
        invoice = result.unwrap().invoices[0]
        by_type = {line.line_type: line.amount for line in invoice.lines}
        assert by_type == {
            InvoiceLineType.TUITION: Decimal("900.00"),
            InvoiceLineType.REGISTRATION: Decimal("50.00"),
        }
        assert sum(line.amount for line in invoice.lines) == invoice.amount

    def test_discount_reason_and_actor_are_carried_on_the_contract(
        self, ctx
    ) -> None:
        result = CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(
            _create_command(
                discount_reason="Sibling discount",
                discount_actor_id="user-99",
            )
        )
        assert result.is_failure is False
        contract = result.unwrap()
        assert contract.discount_reason == "Sibling discount"
        assert contract.discount_actor_id == "user-99"

    def test_discount_without_reason_fails_validation(self, ctx) -> None:
        result = CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command(discount_reason=None))
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "VALIDATION"

    def test_missing_enrollment_404(self, ctx) -> None:
        result = CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command(enrollment_id="nope"))
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_cross_tenant_enrollment_404(self, ctx) -> None:
        result = CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command(enrollment_id="enr-b"))
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_duplicate_contract_per_enrollment_409(self, ctx) -> None:
        handler = CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        )
        first = handler.handle(_create_command())
        assert first.is_failure is False
        second = handler.handle(_create_command())
        assert second.is_failure is True
        error = second.error_or_none()
        assert error is not None and error.code == "CONFLICT"

    def test_negative_total_400(self, ctx) -> None:
        result = CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(
            _create_command(
                base_amount=Decimal("100.00"),
                discount_amount=Decimal("200.00"),
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "VALIDATION"


class TestRecordPayment:
    def test_partial_payment(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        ctx["publisher"].published.clear()
        invoice = ctx["invoices"].list_by_tenant(TENANT_A)[0]
        result = RecordPaymentHandler(
            ctx["invoices"], ctx["payments"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(),
            ctx["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id=str(invoice.id),
                amount=Decimal("400.00"),
                method="CASH",
            )
        )
        assert result.is_failure is False
        payment = result.unwrap()
        assert payment.amount == Decimal("400.00")
        assert payment.method.value == "CASH"
        updated = ctx["invoices"].get_by_id(InvoiceId(str(invoice.id)))
        assert updated is not None
        assert updated.balance == Decimal("550.00")
        assert updated.status.value == "PARTIALLY_PAID"
        event_names = {type(e).__name__ for e in ctx["publisher"].published}
        assert event_names == {"PaymentRecorded"}

    def test_full_payment_settles_invoice(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        ctx["publisher"].published.clear()
        invoice = ctx["invoices"].list_by_tenant(TENANT_A)[0]
        result = RecordPaymentHandler(
            ctx["invoices"], ctx["payments"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(),
            ctx["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id=str(invoice.id),
                amount=Decimal("950.00"),
                method="BANK_TRANSFER",
                reference="tx-1",
            )
        )
        assert result.is_failure is False
        updated = ctx["invoices"].get_by_id(InvoiceId(str(invoice.id)))
        assert updated is not None
        assert updated.status.value == "PAID"
        assert updated.balance == Decimal("0.00")
        event_names = {type(e).__name__ for e in ctx["publisher"].published}
        assert event_names == {"PaymentRecorded", "InvoiceSettled"}

    def test_overpayment_400(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        invoice = ctx["invoices"].list_by_tenant(TENANT_A)[0]
        result = RecordPaymentHandler(
            ctx["invoices"], ctx["payments"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(),
            ctx["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id=str(invoice.id),
                amount=Decimal("9999.00"),
                method="CASH",
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "VALIDATION"

    def test_unknown_method_400(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        invoice = ctx["invoices"].list_by_tenant(TENANT_A)[0]
        result = RecordPaymentHandler(
            ctx["invoices"], ctx["payments"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(),
            ctx["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id=str(invoice.id),
                amount=Decimal("10.00"),
                method="DOGBEARS",
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "VALIDATION"

    def test_missing_invoice_404(self, ctx) -> None:
        result = RecordPaymentHandler(
            ctx["invoices"], ctx["payments"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(),
            ctx["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id="missing",
                amount=Decimal("10.00"),
                method="CASH",
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_cancelled_contract_rejects_payment_409(self, ctx) -> None:
        """A CANCELLED contract must not accept a new payment.

        Cancellation is terminal and does not restate its invoices, so the
        invoice keeps ``PENDING`` and would otherwise remain payable. The
        refusal is a lifecycle conflict (409), and it must leave no payment
        row and no balance change behind."""
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        invoice = ctx["invoices"].list_by_tenant(TENANT_A)[0]
        balance_before = invoice.balance
        status_before = invoice.status

        cancelled = CancelContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
            ctx["refunds"], ctx["uow"], ctx["publisher"],
            DomainEventDispatcher(),
        ).handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        assert cancelled.is_failure is False
        ctx["publisher"].published.clear()

        result = RecordPaymentHandler(
            ctx["invoices"], ctx["payments"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(),
            ctx["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id=str(invoice.id),
                amount=Decimal("100.00"),
                method="CASH",
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "CONFLICT"

        # No side effects: no payment row, no balance/status change, no event.
        assert ctx["payments"].list_by_invoice(TENANT_A, str(invoice.id)) == []
        unchanged = ctx["invoices"].get_by_id(InvoiceId(str(invoice.id)))
        assert unchanged is not None
        assert unchanged.balance == balance_before
        assert unchanged.status == status_before
        assert ctx["publisher"].published == []

    def test_active_contract_still_accepts_payment(self, ctx) -> None:
        """Regression guard: the cancelled-contract check must not touch the
        ordinary ACTIVE path."""
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        invoice = ctx["invoices"].list_by_tenant(TENANT_A)[0]
        result = RecordPaymentHandler(
            ctx["invoices"], ctx["payments"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(),
            ctx["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id=str(invoice.id),
                amount=Decimal("100.00"),
                method="CASH",
            )
        )
        assert result.is_failure is False
        assert len(ctx["payments"].list_by_invoice(TENANT_A, str(invoice.id))) == 1


class TestCancelContract:
    def test_cancel_without_payments(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        ctx["publisher"].published.clear()
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        result = CancelContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
            ctx["refunds"], ctx["uow"], ctx["publisher"],
            DomainEventDispatcher(),
        ).handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        assert result.is_failure is False
        assert result.unwrap().status.value == "CANCELLED"
        event_names = {type(e).__name__ for e in ctx["publisher"].published}
        assert event_names == {"ContractCancelled"}

    def test_cancel_blocked_when_paid_409(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        invoice = ctx["invoices"].list_by_tenant(TENANT_A)[0]
        RecordPaymentHandler(
            ctx["invoices"], ctx["payments"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(),
            ctx["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id=str(invoice.id),
                amount=Decimal("100.00"),
                method="CASH",
            )
        )
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        result = CancelContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
            ctx["refunds"], ctx["uow"], ctx["publisher"],
            DomainEventDispatcher(),
        ).handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "CONFLICT"
        # Contract must still be ACTIVE.
        assert contract.status.value == "ACTIVE"

    def test_cancel_missing_contract_404(self, ctx) -> None:
        result = CancelContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
            ctx["refunds"], ctx["uow"], ctx["publisher"],
            DomainEventDispatcher(),
        ).handle(
            CancelContractCommand(tenant_id=TENANT_A, contract_id="missing")
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_cancel_twice_409(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        handler = CancelContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
            ctx["refunds"], ctx["uow"], ctx["publisher"],
            DomainEventDispatcher(),
        )
        first = handler.handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        assert first.is_failure is False
        second = handler.handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        assert second.is_failure is True
        error = second.error_or_none()
        assert error is not None and error.code == "CONFLICT"


class TestQueries:
    def test_get_contract_by_id(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        result = GetContractByIdHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
        ).handle(
            GetContractByIdQuery(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        assert result.is_failure is False
        assert result.unwrap().id == str(contract.id)

    def test_get_contract_cross_tenant_404(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        result = GetContractByIdHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
        ).handle(
            GetContractByIdQuery(
                tenant_id=TENANT_B, contract_id=str(contract.id)
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_get_contract_by_enrollment(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        result = GetContractByEnrollmentHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
        ).handle(
            GetContractByEnrollmentQuery(
                tenant_id=TENANT_A, enrollment_id="enr-a"
            )
        )
        assert result.is_failure is False

    def test_get_contract_by_missing_enrollment_404(self, ctx) -> None:
        result = GetContractByEnrollmentHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
        ).handle(
            GetContractByEnrollmentQuery(
                tenant_id=TENANT_A, enrollment_id="missing"
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_list_contracts_tenant_scoped(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        result = ListContractsHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
        ).handle(ListContractsQuery(tenant_id=TENANT_A))
        assert result.is_failure is False
        assert len(result.unwrap()) == 1
        result_b = ListContractsHandler(
            ctx["contracts"], ctx["invoices"], ctx["payments"],
        ).handle(ListContractsQuery(tenant_id=TENANT_B))
        assert result_b.unwrap() == []

    def test_get_invoice_and_lists(self, ctx) -> None:
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        invoice = ctx["invoices"].list_by_tenant(TENANT_A)[0]
        got = GetInvoiceByIdHandler(
            ctx["invoices"], ctx["payments"],
        ).handle(
            GetInvoiceByIdQuery(
                tenant_id=TENANT_A, invoice_id=str(invoice.id)
            )
        )
        assert got.is_failure is False
        listed = ListInvoicesHandler(
            ctx["invoices"], ctx["payments"],
        ).handle(ListInvoicesQuery(tenant_id=TENANT_A))
        assert len(listed.unwrap()) == 1
        by_contract = ListInvoicesByContractHandler(
            ctx["invoices"], ctx["payments"],
        ).handle(
            ListInvoicesByContractQuery(
                tenant_id=TENANT_A, contract_id=invoice.contract_id
            )
        )
        assert len(by_contract.unwrap()) == 1
        payments = ListPaymentsByInvoiceHandler(
            ctx["payments"],
        ).handle(
            ListPaymentsByInvoiceQuery(
                tenant_id=TENANT_A, invoice_id=str(invoice.id)
            )
        )
        assert payments.unwrap() == []


def test_tenant_parity_guard_in_queries_present(ctx) -> None:
    # Every query handler applies the tenant parity guard (404 — never
    # data from another tenant).
    CreateContractHandler(
        ctx["contracts"], ctx["invoices"], ctx["uow"],
        ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
    ).handle(_create_command())
    contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
    result = ListInvoicesByContractHandler(
        ctx["invoices"], ctx["payments"],
    ).handle(
        ListInvoicesByContractQuery(
            tenant_id=TENANT_B, contract_id=str(contract.id)
        )
    )
    # Tenant-scoped list: empty for the other tenant (never raises, never
    # leaks A's invoices to B).
    assert result.unwrap() == []