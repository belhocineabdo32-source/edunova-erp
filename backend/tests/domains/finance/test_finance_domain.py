"""BCMP-008 (Finance BC) — domain tests (ADR-035 §4/§5).

Covers: the ratified catalog (FinancialContract / Invoice / Payment —
1:1 with the production tables; the later ADR-049/ADR-050 collection
vocabulary — BillingAccount / PaymentAllocation — is covered by
``test_billing_account_domain.py``), the ratified lifecycle (contract created ACTIVE —
legacy truth; ACTIVE -> CANCELLED terminal; invoice PENDING ->
PARTIALLY_PAID -> PAID driven by payment application — PAID exactly at
balance == 0), the production invariants (contract total
base - discount + fee >= 0; payment amount <= invoice balance —
legacy PaymentAmountException parity), the frozen v1 event catalog
(ContractCreated / ContractCancelled / InvoiceIssued / PaymentRecorded /
InvoiceSettled — tenant_id on every event; ContractActivated stays
un-emitted — no DRAFT activation command), and tenant-by-construction.
Rejected island vocabulary is intentionally never imported.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.entities.invoice_line import InvoiceLineItem
from app.domains.finance.entities.payment import Payment
from app.domains.finance.events.contract_cancelled import ContractCancelled
from app.domains.finance.events.contract_created import ContractCreated
from app.domains.finance.events.invoice_issued import InvoiceIssued
from app.domains.finance.events.invoice_settled import InvoiceSettled
from app.domains.finance.events.payment_recorded import PaymentRecorded
from app.domains.finance.exceptions import (
    InvalidFinanceResultError,
    InvalidFinanceStateError,
)
from app.domains.finance.identifiers import FinancialContractId
from app.domains.finance.value_objects.contract_status import ContractStatus
from app.domains.finance.value_objects.invoice_line_type import InvoiceLineType
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.finance.value_objects.payment_method import PaymentMethod

TENANT = "school-1"


def _contract(**kw) -> FinancialContract:
    base = {
        "tenant_id": TENANT,
        "enrollment_id": "enr-1",
        "currency": "DZD",
        "base_amount": Decimal("1000.00"),
        "discount_amount": Decimal("100.00"),
        "registration_fee": Decimal("50.00"),
        "discount_reason": "P2 test discount",
    }
    base.update(kw)
    return FinancialContract.create(**base)


def _invoice(**kw) -> Invoice:
    base = {
        "tenant_id": TENANT,
        "contract_id": "ctr-1",
        "number": "INV-CTR1TEST",
        "due_date": date(2026, 9, 1),
        "amount": Decimal("950.00"),
    }
    base.update(kw)
    return Invoice.create(**base)


def _payment(**kw) -> Payment:
    base = {
        "tenant_id": TENANT,
        "invoice_id": "inv-1",
        "enrollment_id": "enr-1",
        "amount": Decimal("500.00"),
        "method": PaymentMethod.CASH,
    }
    base.update(kw)
    return Payment.create(**base)


class TestContractCreate:
    def test_creates_active_with_tenant(self) -> None:
        contract = _contract()
        assert contract.status is ContractStatus.ACTIVE
        assert contract.tenant_id == TENANT
        assert contract.enrollment_id == "enr-1"
        assert contract.currency == "DZD"

    def test_total_invariant_base_negative_rejected(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _contract(base_amount=Decimal("-1.00"))

    def test_total_invariant_negative_after_discount_rejected(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _contract(
                base_amount=Decimal("100.00"),
                discount_amount=Decimal("200.00"),
            )

    def test_emits_contract_created_with_tenant(self) -> None:
        contract = _contract()
        events = contract.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, ContractCreated)
        assert event.tenant_id == TENANT
        assert event.enrollment_id == "enr-1"
        assert event.contract_id == str(contract.id)
        assert event.status == "ACTIVE"

    def test_contract_activated_event_exists_but_unemitted(self) -> None:
        # Frozen catalog (ADR-035 §7): the class exists; no DRAFT
        # activation command exists in the v1 surface (legacy creates
        # ACTIVE directly) — it must never be emitted by create.
        from app.domains.finance.events.contract_activated import (
            ContractActivated,
        )

        assert ContractActivated is not None
        contract = _contract()
        assert not any(
            isinstance(e, ContractActivated)
            for e in contract.pull_events()
        )

    def test_assignable_contract_id(self) -> None:
        cid = FinancialContractId("fixed-id")
        other = _contract(contract_id=cid, enrollment_id="enr-2")
        assert other.id == cid


class TestContractDiscountAudit:
    def test_discount_requires_a_reason(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _contract(discount_reason=None)

    def test_blank_reason_is_rejected(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _contract(discount_reason="   ")

    def test_reason_and_actor_are_recorded(self) -> None:
        contract = _contract(
            discount_reason="  Sibling discount  ",
            discount_actor_id="user-42",
        )
        assert contract.discount_reason == "Sibling discount"
        assert contract.discount_actor_id == "user-42"

    def test_zero_discount_allows_no_reason(self) -> None:
        contract = _contract(
            discount_amount=Decimal("0.00"), discount_reason=None
        )
        assert contract.discount_reason is None

class TestContractCancel:
    def test_active_cancelled_terminal(self) -> None:
        contract = _contract()
        contract.pull_events()  # consume ContractCreated
        contract.cancel()
        assert contract.status is ContractStatus.CANCELLED
        events = contract.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], ContractCancelled)
        assert events[0].tenant_id == TENANT
        assert events[0].status == "CANCELLED"

    def test_cancel_from_cancelled_rejected(self) -> None:
        contract = _contract()
        contract.cancel()
        contract.pull_events()
        with pytest.raises(InvalidFinanceStateError):
            contract.cancel()

    def test_increments_version(self) -> None:
        contract = _contract()
        contract.pull_events()
        assert contract.version == 1
        contract.cancel()
        assert contract.version == 2


class TestInvoiceIssuance:
    def test_issue_pending_with_balance(self) -> None:
        invoice = _invoice()
        assert invoice.status is InvoiceStatus.PENDING
        assert invoice.balance == invoice.amount
        assert invoice.tenant_id == TENANT
        assert invoice.contract_id == "ctr-1"
        events = invoice.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], InvoiceIssued)
        assert events[0].tenant_id == TENANT
        assert events[0].due_date == date(2026, 9, 1)
        assert events[0].balance == invoice.amount


class TestInvoiceLines:
    def test_default_aggregate_tuition_line_matches_amount(self) -> None:
        invoice = _invoice()
        assert len(invoice.lines) == 1
        line = invoice.lines[0]
        assert line.line_type is InvoiceLineType.TUITION
        assert line.amount == invoice.amount

    def test_explicit_items_split_tuition_and_registration(self) -> None:
        invoice = _invoice(
            amount=Decimal("950.00"),
            line_items=(
                InvoiceLineItem(
                    line_type=InvoiceLineType.TUITION,
                    amount=Decimal("900.00"),
                ),
                InvoiceLineItem(
                    line_type=InvoiceLineType.REGISTRATION,
                    amount=Decimal("50.00"),
                ),
            ),
        )
        assert sum(line.amount for line in invoice.lines) == invoice.amount
        assert {line.line_type for line in invoice.lines} == {
            InvoiceLineType.TUITION,
            InvoiceLineType.REGISTRATION,
        }

    def test_line_sum_must_equal_amount(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _invoice(
                line_items=(
                    InvoiceLineItem(
                        line_type=InvoiceLineType.TUITION,
                        amount=Decimal("900.00"),
                    ),
                )
            )

    def test_negative_line_rejected(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _invoice(
                line_items=(
                    InvoiceLineItem(
                        line_type=InvoiceLineType.TUITION,
                        amount=Decimal("-1.00"),
                    ),
                    InvoiceLineItem(
                        line_type=InvoiceLineType.REGISTRATION,
                        amount=Decimal("951.00"),
                    ),
                )
            )


class TestPaymentApplication:
    def test_partial_payment(self) -> None:
        invoice = _invoice()
        invoice.pull_events()
        settled = invoice.apply_payment(Decimal("400.00"))
        assert settled is False
        assert invoice.balance == Decimal("550.00")
        assert invoice.status is InvoiceStatus.PARTIALLY_PAID
        assert invoice.version == 2
        # No InvoiceSettled yet.
        assert invoice.pull_events() == []

    def test_full_payment_settles(self) -> None:
        invoice = _invoice()
        invoice.pull_events()
        settled = invoice.apply_payment(invoice.amount)
        assert settled is True
        assert invoice.balance == Decimal("0.00")
        assert invoice.status is InvoiceStatus.PAID
        events = invoice.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], InvoiceSettled)
        assert events[0].tenant_id == TENANT
        assert events[0].contract_id == "ctr-1"
        assert events[0].balance == Decimal("0.00")
        assert events[0].status == "PAID"

    def test_partial_then_settle(self) -> None:
        invoice = _invoice(amount=Decimal("950.00"))
        invoice.pull_events()
        invoice.apply_payment(Decimal("600.00"))
        invoice.pull_events()
        settled = invoice.apply_payment(Decimal("350.00"))
        assert settled is True
        assert invoice.status is InvoiceStatus.PAID
        events = invoice.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], InvoiceSettled)

    def test_overpayment_rejected(self) -> None:
        invoice = _invoice()
        invoice.pull_events()
        with pytest.raises(InvalidFinanceResultError):
            invoice.apply_payment(Decimal("950.01"))
        assert invoice.balance == invoice.amount
        assert invoice.status is InvoiceStatus.PENDING

    def test_negative_payment_rejected(self) -> None:
        invoice = _invoice()
        with pytest.raises(InvalidFinanceResultError):
            invoice.apply_payment(Decimal("-1.00"))

    def test_payment_on_settled_invoice_rejected(self) -> None:
        invoice = _invoice()
        invoice.apply_payment(invoice.amount)
        invoice.pull_events()
        # Overpayment on a settled invoice resolves to the amount-exceeds-
        # balance invariant -> InvalidFinanceResultError (400 — legacy
        # PaymentAmountException parity), not the state error.
        with pytest.raises(InvalidFinanceResultError):
            invoice.apply_payment(Decimal("1.00"))


class TestPaymentCreate:
    def test_creates_with_tenant_and_event(self) -> None:
        payment = _payment()
        assert payment.tenant_id == TENANT
        assert payment.invoice_id == "inv-1"
        assert payment.method is PaymentMethod.CASH
        assert payment.paid_at is not None
        events = payment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], PaymentRecorded)
        assert events[0].tenant_id == TENANT
        assert events[0].enrollment_id == "enr-1"
        assert events[0].method == "CASH"
        assert events[0].event_version == 2

    def test_reference_optional(self) -> None:
        payment = _payment(reference="bank-slip-42")
        assert payment.reference == "bank-slip-42"
        plain = _payment()
        assert plain.reference is None

    def test_negative_amount_rejected(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _payment(amount=Decimal("-5.00"))


class TestRejectedVocabularyAbsent:
    def test_no_island_concepts_importable_from_finance_package(self) -> None:
        # ADR-035 §3/§11 — the island vocabulary is retired; the ratified
        # package must not export any of it.
        import app.domains.finance as finance_pkg

        exports = set(finance_pkg.__all__)
        assert not exports & {
            "BillingAccount",
            "CashSession",
            "LedgerEntry",
            "Refund",
            "PaymentRequest",
            "CreditTransfer",
            "FinancialDiscount",
        }

    def test_domain_events_never_exist(self) -> None:
        import importlib

        for module in (
            "app.domains.finance.events.cash_session_opened",
            "app.domains.finance.events.refund_issued",
            "app.domains.finance.events.ledger_entry_recorded",
            "app.domains.finance.events.payment_request_created",
        ):
            with pytest.raises(ImportError):
                importlib.import_module(module)


class TestTimestampParity:
    def test_created_at_utc_aware(self) -> None:
        contract = _contract()
        assert contract.created_at.tzinfo is UTC
        invoice = _invoice()
        assert invoice.created_at.tzinfo is UTC

    def test_payment_paid_at_utc_aware(self) -> None:
        payment = _payment()
        assert payment.paid_at.tzinfo is UTC

    def test_explicit_paid_at_preserved(self) -> None:
        stamp = datetime(2026, 8, 4, 12, 0, tzinfo=UTC)
        payment = _payment(paid_at=stamp)
        assert payment.paid_at == stamp