from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, date
from decimal import Decimal

from app.domains.finance.entities.invoice_line import InvoiceLine, InvoiceLineItem
from app.domains.finance.events.invoice_issued import InvoiceIssued
from app.domains.finance.events.invoice_settled import InvoiceSettled
from app.domains.finance.exceptions import (
    InvalidFinanceResultError,
    InvalidFinanceStateError,
)
from app.domains.finance.identifiers import InvoiceId
from app.domains.finance.value_objects.invoice_line_type import InvoiceLineType
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class Invoice(AggregateRoot[InvoiceId]):
    """Production-aligned Invoice aggregate (ADR-035 §4) — 1:1 with the
    live ``invoices`` table.

    Tenant-by-construction: ``tenant_id`` on every row. ``contract_id``
    is the FK identity anchor to the owning FinancialContract (ADR-035
    §4). ``amount`` is the contract total (base - discount + fee);
    ``balance`` starts at ``amount`` and is reduced by recorded payments
    (production truth: legacy ``BillingService.record_payment``). The
    invoice number is unique per contract (``uq_invoice_number_per_contract``
    — live constraint, preserved).

    Lifecycle (ADR-035 §5): PENDING -> PARTIALLY_PAID -> PAID (terminal
    when balance == 0 — InvoiceSettled); no ratified command re-opens a
    settled invoice.
    """

    tenant_id: str
    contract_id: str
    number: str
    due_date: date
    amount: Decimal
    balance: Decimal
    status: InvoiceStatus = InvoiceStatus.PENDING
    created_at: datetime | None = None
    # ADR-048 (GC-1 = B) — the billing period this invoice covers. Both
    # ``None`` on the legacy one-shot invoice (existing contracts keep the
    # exact prior shape); a monthly invoice carries both. The partial
    # unique index ``uq_invoice_period_per_contract`` makes one invoice
    # per (contract, period_start) the database-level idempotency rule.
    period_start: date | None = None
    period_end: date | None = None
    # P2 — the money components. Empty on read models that did not load
    # them; every newly issued invoice is built from items that must sum
    # to ``amount`` exactly.
    lines: tuple[InvoiceLine, ...] = ()

    @staticmethod
    def create(
        *,
        tenant_id: str,
        contract_id: str,
        number: str,
        due_date: date,
        amount: Decimal,
        invoice_id: InvoiceId | None = None,
        period_start: date | None = None,
        period_end: date | None = None,
        line_items: tuple[InvoiceLineItem, ...] = (),
    ) -> "Invoice":
        """Issue an invoice (InvoiceIssued — emitted by the CreateContract
        and IssuePeriodInvoices handlers).

        P2: ``line_items`` are the money components. Their sum must equal
        ``amount`` exactly (the invoice-level accounting invariant), and
        each component is non-negative — a discount reduces the tuition
        component before it is passed here. Callers that do not model
        components explicitly get the legacy aggregate ``TUITION`` line
        (D4 backfill semantics), so the invariant holds on every path.
        """
        if not line_items and amount > 0:
            line_items = (
                InvoiceLineItem(
                    line_type=InvoiceLineType.TUITION, amount=amount
                ),
            )
        line_total = sum((item.amount for item in line_items), Decimal("0"))
        if line_total != amount:
            raise InvalidFinanceResultError(
                "invoice line items must sum to the invoice amount"
            )
        final_id = invoice_id or InvoiceId(str(uuid.uuid4()))
        invoice = Invoice(
            id=final_id,
            tenant_id=tenant_id,
            contract_id=contract_id,
            number=number,
            due_date=due_date,
            amount=amount,
            balance=amount,
            created_at=datetime.now(UTC),
            period_start=period_start,
            period_end=period_end,
            lines=tuple(
                InvoiceLine.create(
                    tenant_id=tenant_id,
                    invoice_id=str(final_id),
                    item=item,
                )
                for item in line_items
            ),
        )
        invoice.record_event(
            InvoiceIssued(
                aggregate_id=str(invoice.id),
                aggregate_type="Invoice",
                invoice_id=str(invoice.id),
                tenant_id=tenant_id,
                contract_id=contract_id,
                number=number,
                due_date=due_date,
                amount=amount,
                balance=amount,
                status=invoice.status.value,
                period_start=period_start,
                period_end=period_end,
            )
        )
        return invoice

    def apply_payment(self, amount: Decimal) -> bool:
        """Apply a payment to the balance (RecordPayment).

        Production truth (legacy ``BillingService.record_payment``):
        amount > balance is rejected; balance -= amount; status flips
        PAID exactly when balance == 0, else PARTIALLY_PAID. Emits
        InvoiceSettled when the invoice reaches PAID (ADR-035 §7).
        Returns True when the invoice became settled."""

        if amount < 0:
            raise InvalidFinanceResultError(
                "payment amount cannot be negative"
            )
        if amount > self.balance:
            raise InvalidFinanceResultError(
                f"payment amount {amount} exceeds invoice balance "
                f"{self.balance}"
            )
        new_balance = self.balance - amount
        target = (
            InvoiceStatus.PAID
            if new_balance == 0
            else InvoiceStatus.PARTIALLY_PAID
        )
        if not self.status.can_transition_to(target):
            raise InvalidFinanceStateError(
                f"Cannot transition from {self.status.value} to "
                f"{target.value}"
            )
        self.balance = new_balance
        self.status = target
        self._increment_version()
        settled = new_balance == 0
        if settled:
            self.record_event(
                InvoiceSettled(
                    aggregate_id=str(self.id),
                    aggregate_type="Invoice",
                    invoice_id=str(self.id),
                    tenant_id=self.tenant_id,
                    contract_id=self.contract_id,
                    number=self.number,
                    amount=self.amount,
                    balance=self.balance,
                    status=self.status.value,
                )
            )
        return settled

    def reverse_allocation(self, amount: Decimal) -> None:
        """Undo one applied allocation (ADR-050 ``A-I-8``).

        The invoice balance is restored by ``amount``; the invariant
        ``balance + amount <= amount`` is the bound the ADR states. A
        reversal is the only path back out of ``PAID``: ADR-050 ``A-5``
        corrects by an audited reversing row instead of editing history,
        so the status is recomputed directly rather than through the
        payment lifecycle table (which treats PAID as terminal for
        forward payments). No new event is invented here — ADR-050 §7
        ratifies only the two allocation events.
        """
        if amount <= 0:
            raise InvalidFinanceResultError(
                "reversal amount must be positive"
            )
        if self.status == InvoiceStatus.CANCELLED:
            raise InvalidFinanceStateError(
                "cannot reverse an allocation on a CANCELLED invoice"
            )
        if self.balance + amount > self.amount:
            raise InvalidFinanceResultError(
                f"reversal amount {amount} would exceed invoice amount "
                f"{self.amount}"
            )
        self.balance = self.balance + amount
        self.status = (
            InvoiceStatus.PENDING
            if self.balance == self.amount
            else InvoiceStatus.PARTIALLY_PAID
        )
        self._increment_version()