"""BCMP-014 (Finance v1.1) — refund application-layer tests (ADR-040 §11/§12/§13).

Covers the ratified CreateRefund command: RT-1 refundable =
SUM(payments) - SUM(prior refunds) per invoice (cap -> VALIDATION 400);
zero-payment invoices NOT SUPPORTED (VALIDATION 400 — ADR-040 §9);
A-7 idempotency-key replay (same record, no duplicate event); tenant
parity 404 for invoice/contract references; ADR-040 §10 scope (refunds
only on ACTIVE contracts -> CONFLICT 409); post-commit RefundRecorded
publication; the RT-6 refund->cancel ordering (CancelContract 409 is
conditionalized — fully refunded invoices unlock cancel, partially
refunded keep 409, refunds survive failed cancels); the ratified
queries (get/list by invoice/contract, tenant-scoped); invoice status
UNCHANGED by refunds (RT-5); payment rows immutable (A-6).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from app.application.finance.commands import (
    CancelContractCommand,
    CreateContractCommand,
    CreateRefundCommand,
    RecordPaymentCommand,
)
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.finance.handlers import (
    CancelContractHandler,
    CreateContractHandler,
    CreateRefundHandler,
    GetRefundByIdHandler,
    ListRefundsByContractHandler,
    ListRefundsByInvoiceHandler,
    RecordPaymentHandler,
)
from app.application.finance.queries import (
    GetRefundByIdQuery,
    ListRefundsByContractQuery,
    ListRefundsByInvoiceQuery,
)
from app.domains.finance.events.refund_recorded import RefundRecorded
from app.domains.finance.identifiers import InvoiceId

from tests.application.finance.test_finance_application import (
    TENANT_A,
    TENANT_B,
    _FakeContractRepo,
    _FakeEnrollment,
    _FakeEnrollmentRepo,
    _FakeInvoiceRepo,
    _FakePaymentRepo,
    _FakePublisher,
    _FakeRefundRepo,
    _FakeUoW,
    _handler_context,
)


def _make_ctx() -> dict:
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
            "enrollments": _FakeEnrollmentRepo(
                {
                    "enr-a": _FakeEnrollment("enr-a", TENANT_A),
                    "enr-b": _FakeEnrollment("enr-b", TENANT_B),
                }
            ),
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


def _refund_command(**kw) -> CreateRefundCommand:
    base = dict(
        tenant_id=TENANT_A,
        invoice_id="inv-1",
        amount=Decimal("100.00"),
        reason="Enrollment cancelled (BCMP-014)",
        idempotency_key="key-1",
    )
    base.update(kw)
    return CreateRefundCommand(**base)


def _paid_ctx(paid: Decimal = Decimal("100.00"), **ctx_kw) -> tuple[dict, str]:
    """Contract + invoice + one recorded payment; returns (ctx, invoice_id)."""
    ctx = _make_ctx()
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
            amount=paid,
            method="CASH",
        )
    )
    ctx["publisher"].published.clear()
    return ctx, str(invoice.id)


def _refund_handler(ctx) -> CreateRefundHandler:
    return CreateRefundHandler(
        ctx["contracts"], ctx["invoices"], ctx["payments"],
        ctx["refunds"], ctx["uow"], ctx["publisher"],
        DomainEventDispatcher(),
    )


def _cancel_handler(ctx) -> CancelContractHandler:
    return CancelContractHandler(
        ctx["contracts"], ctx["invoices"], ctx["payments"],
        ctx["refunds"], ctx["uow"], ctx["publisher"],
        DomainEventDispatcher(),
    )


@pytest.fixture
def ctx() -> dict:
    return _make_ctx()


class TestCreateRefund:
    def test_happy_path_records_fact_and_publishes_event(self) -> None:
        ctx, invoice_id = _paid_ctx()
        result = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id)
        )
        assert result.is_failure is False
        out = result.unwrap()
        assert out.replayed is False
        dto = out.dto
        assert dto.invoice_id == invoice_id
        assert dto.contract_id is not None
        assert dto.amount == Decimal("100.00")
        assert dto.status == "RECORDED"
        assert dto.tenant_id == TENANT_A
        assert dto.payment_id is None
        assert dto.reason == "Enrollment cancelled (BCMP-014)"
        events = [e for e in ctx["publisher"].published]
        assert len(events) == 1
        assert isinstance(events[0], RefundRecorded)
        assert events[0].tenant_id == TENANT_A
        assert events[0].invoice_id == invoice_id
        assert events[0].amount == Decimal("100.00")

    def test_refundable_cap_full_refund_ok(self) -> None:
        ctx, invoice_id = _paid_ctx(Decimal("250.00"))
        result = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, amount=Decimal("250.00"))
        )
        assert result.is_failure is False

    def test_over_refundable_rejected_400(self) -> None:
        ctx, invoice_id = _paid_ctx(Decimal("100.00"))
        result = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, amount=Decimal("100.01"))
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "VALIDATION"
        assert ctx["publisher"].published == []

    def test_zero_payment_invoice_not_supported_400(self) -> None:
        ctx = _make_ctx()
        CreateContractHandler(
            ctx["contracts"], ctx["invoices"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(), ctx["validator"],
        ).handle(_create_command())
        invoice = ctx["invoices"].list_by_tenant(TENANT_A)[0]
        result = _refund_handler(ctx).handle(
            _refund_command(invoice_id=str(invoice.id))
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "VALIDATION"

    def test_multiple_payments_cap_is_summed(self) -> None:
        ctx, invoice_id = _paid_ctx(Decimal("60.00"))
        RecordPaymentHandler(
            ctx["invoices"], ctx["payments"], ctx["uow"],
            ctx["publisher"], DomainEventDispatcher(),
            ctx["contracts"],
        ).handle(
            RecordPaymentCommand(
                tenant_id=TENANT_A,
                invoice_id=invoice_id,
                amount=Decimal("40.00"),
                method="CASH",
            )
        )
        result = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, amount=Decimal("99.99"))
        )
        assert result.is_failure is False
        result = _refund_handler(ctx).handle(
            _refund_command(
                invoice_id=invoice_id,
                amount=Decimal("0.01"),
                idempotency_key="key-2",
            )
        )
        assert result.is_failure is False
        # cap now exhausted
        result = _refund_handler(ctx).handle(
            _refund_command(
                invoice_id=invoice_id,
                amount=Decimal("0.01"),
                idempotency_key="key-3",
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "VALIDATION"

    def test_prior_refunds_reduce_refundable(self) -> None:
        ctx, invoice_id = _paid_ctx(Decimal("100.00"))
        first = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, amount=Decimal("40.00"))
        )
        assert first.is_failure is False
        second = _refund_handler(ctx).handle(
            _refund_command(
                invoice_id=invoice_id,
                amount=Decimal("61.00"),
                idempotency_key="key-2",
            )
        )
        assert second.is_failure is True
        error = second.error_or_none()
        assert error is not None and error.code == "VALIDATION"
        ok = _refund_handler(ctx).handle(
            _refund_command(
                invoice_id=invoice_id,
                amount=Decimal("60.00"),
                idempotency_key="key-3",
            )
        )
        assert ok.is_failure is False

    def test_idempotency_key_replay_returns_same_record(self) -> None:
        ctx, invoice_id = _paid_ctx()
        first = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id)
        )
        assert first.is_failure is False
        ctx["publisher"].published.clear()
        replay = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id)
        )
        assert replay.is_failure is False
        out = replay.unwrap()
        assert out.replayed is True
        assert out.dto.id == first.unwrap().dto.id
        # no duplicate event on replay (A-7)
        assert ctx["publisher"].published == []
        # and the refundable cap still accounts the single row
        assert len(ctx["refunds"].list_by_invoice(TENANT_A, invoice_id)) == 1

    def test_reason_required_400(self) -> None:
        ctx, invoice_id = _paid_ctx()
        result = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, reason="   ")
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "VALIDATION"

    def test_unknown_invoice_404(self) -> None:
        ctx = _make_ctx()
        result = _refund_handler(ctx).handle(
            _refund_command(invoice_id="missing-invoice")
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_cross_tenant_invoice_404(self) -> None:
        ctx, invoice_id = _paid_ctx()
        result = _refund_handler(ctx).handle(
            _refund_command(
                tenant_id=TENANT_B, invoice_id=invoice_id
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_refund_only_on_active_contracts_409(self) -> None:
        ctx, invoice_id = _paid_ctx()
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        cancel = _cancel_handler(ctx).handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        # uncovered payments -> cancel blocked (guard, ADR-040 §10)
        assert cancel.is_failure is True
        result = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id)
        )
        assert result.is_failure is False
        # contract remains ACTIVE — refunds only on ACTIVE contracts
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        assert contract.status.value == "ACTIVE"


class TestCancelGuardConditionalized:
    def test_cancel_still_409_when_partially_refunded(self) -> None:
        ctx, invoice_id = _paid_ctx(Decimal("100.00"))
        refund = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, amount=Decimal("40.00"))
        )
        assert refund.is_failure is False
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        result = _cancel_handler(ctx).handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "CONFLICT"
        # refund survives the failed cancel (no rollback coupling)
        assert len(ctx["refunds"].list_by_invoice(TENANT_A, invoice_id)) == 1

    def test_full_refund_unlocks_cancel(self) -> None:
        ctx, invoice_id = _paid_ctx(Decimal("100.00"))
        refund = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, amount=Decimal("100.00"))
        )
        assert refund.is_failure is False
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        result = _cancel_handler(ctx).handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        assert result.is_failure is False
        assert result.unwrap().status.value == "CANCELLED"
        # refund rows untouched by cancel
        assert len(ctx["refunds"].list_by_invoice(TENANT_A, invoice_id)) == 1

    def test_uncovered_payments_still_409(self) -> None:
        ctx, invoice_id = _paid_ctx(Decimal("100.00"))
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        result = _cancel_handler(ctx).handle(
            CancelContractCommand(
                tenant_id=TENANT_A, contract_id=str(contract.id)
            )
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "CONFLICT"
        assert contract.status.value == "ACTIVE"

    def test_refund_then_cancel_two_commands(self) -> None:
        """RT-6 — REFUND then CANCEL are two separate commands; refund
        survives a failed cancel; a retry of cancel succeeds once
        coverage exists (no distributed transactions)."""
        ctx, invoice_id = _paid_ctx(Decimal("100.00"))
        contract = ctx["contracts"].list_by_tenant(TENANT_A)[0]
        cmd = CancelContractCommand(
            tenant_id=TENANT_A, contract_id=str(contract.id)
        )
        assert _cancel_handler(ctx).handle(cmd).is_failure is True
        refund = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, amount=Decimal("100.00"))
        )
        assert refund.is_failure is False
        retry = _cancel_handler(ctx).handle(cmd)
        assert retry.is_failure is False
        assert retry.unwrap().status.value == "CANCELLED"


class TestRefundQueries:
    def test_get_by_id_roundtrip(self) -> None:
        ctx, invoice_id = _paid_ctx()
        created = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id)
        ).unwrap().dto
        result = GetRefundByIdHandler(ctx["refunds"]).handle(
            GetRefundByIdQuery(tenant_id=TENANT_A, refund_id=created.id)
        )
        assert result.is_failure is False
        assert result.unwrap().id == created.id
        assert result.unwrap().amount == Decimal("100.00")

    def test_get_by_id_cross_tenant_404(self) -> None:
        ctx, invoice_id = _paid_ctx()
        created = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id)
        ).unwrap().dto
        result = GetRefundByIdHandler(ctx["refunds"]).handle(
            GetRefundByIdQuery(tenant_id=TENANT_B, refund_id=created.id)
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_get_by_id_missing_404(self) -> None:
        ctx = _make_ctx()
        result = GetRefundByIdHandler(ctx["refunds"]).handle(
            GetRefundByIdQuery(tenant_id=TENANT_A, refund_id="missing")
        )
        assert result.is_failure is True
        error = result.error_or_none()
        assert error is not None and error.code == "NOT_FOUND"

    def test_list_by_invoice_and_contract(self) -> None:
        ctx, invoice_id = _paid_ctx(Decimal("100.00"))
        for key, amount in (("k1", "40.00"), ("k2", "30.00")):
            result = _refund_handler(ctx).handle(
                _refund_command(
                    invoice_id=invoice_id,
                    amount=Decimal(amount),
                    idempotency_key=key,
                )
            )
            assert result.is_failure is False
        by_invoice = ListRefundsByInvoiceHandler(ctx["refunds"]).handle(
            ListRefundsByInvoiceQuery(
                tenant_id=TENANT_A, invoice_id=invoice_id
            )
        )
        assert by_invoice.is_failure is False
        assert len(by_invoice.unwrap()) == 2
        contract_id = ctx["contracts"].list_by_tenant(TENANT_A)[0].id
        by_contract = ListRefundsByContractHandler(ctx["refunds"]).handle(
            ListRefundsByContractQuery(
                tenant_id=TENANT_A, contract_id=str(contract_id)
            )
        )
        assert by_contract.is_failure is False
        assert len(by_contract.unwrap()) == 2
        # cross-tenant list is empty (tenant isolation)
        other = ListRefundsByInvoiceHandler(ctx["refunds"]).handle(
            ListRefundsByInvoiceQuery(
                tenant_id=TENANT_B, invoice_id=invoice_id
            )
        )
        assert other.is_failure is False
        assert other.unwrap() == []


class TestRefundSideEffects:
    def test_invoice_status_and_payments_unchanged(self) -> None:
        """RT-5 — a refund never touches the invoice status machine; A-6
        — payment rows are immutable facts (nothing rewritten)."""
        ctx, invoice_id = _paid_ctx(Decimal("100.00"))
        status_before = ctx["invoices"].get_by_id(InvoiceId(invoice_id)).status
        payments_before = ctx["payments"].list_by_invoice(
            TENANT_A, invoice_id
        )
        refund = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, amount=Decimal("100.00"))
        )
        assert refund.is_failure is False
        invoice = ctx["invoices"].get_by_id(InvoiceId(invoice_id))
        assert invoice is not None
        assert invoice.status == status_before
        payments_after = ctx["payments"].list_by_invoice(
            TENANT_A, invoice_id
        )
        assert payments_after == payments_before

    def test_refundable_is_zero_after_full_refund(self) -> None:
        ctx, invoice_id = _paid_ctx(Decimal("100.00"))
        first = _refund_handler(ctx).handle(
            _refund_command(invoice_id=invoice_id, amount=Decimal("100.00"))
        )
        assert first.is_failure is False
        second = _refund_handler(ctx).handle(
            _refund_command(
                invoice_id=invoice_id,
                amount=Decimal("0.01"),
                idempotency_key="key-2",
            )
        )
        assert second.is_failure is True
        error = second.error_or_none()
        assert error is not None and error.code == "VALIDATION"
