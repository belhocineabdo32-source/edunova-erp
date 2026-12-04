from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.domains.finance.events.payment_recorded import PaymentRecorded
from app.domains.finance.exceptions import InvalidFinanceResultError
from app.domains.finance.identifiers import PaymentId
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class Payment(AggregateRoot[PaymentId]):
    """Production-aligned Payment aggregate (ADR-035 §4) — 1:1 with the
    live ``payments`` table.

    Tenant-by-construction (R-1): ``tenant_id`` on every row.
    ``invoice_id`` is the FK identity anchor to the owning Invoice
    (ADR-035 §4 — payments belong to invoices; single-writer: Finance
    owns all three tables). No overpayment: the amount is validated
    against the invoice balance at the aggregate root of the operation
    (Invoice.apply_payment, ADR-035 §5 — legacy ``PaymentAmountException``
    parity).
    """

    tenant_id: str
    invoice_id: str
    amount: Decimal
    method: PaymentMethod
    reference: str | None = None
    paid_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        invoice_id: str,
        enrollment_id: str,
        amount: Decimal,
        method: PaymentMethod,
        reference: str | None = None,
        paid_at: datetime | None = None,
        payment_id: PaymentId | None = None,
    ) -> Payment:
        """Create a payment (RecordPayment).

        The overpayment check happens on the invoice (amount <= balance)
        before the payment is created — no unanchored or overpaying
        payment rows exist (production truth).

        ``enrollment_id`` is the correlation identity resolved from the
        Invoice -> FinancialContract -> enrollment_id chain
        (I-002 / DOMAIN_EVENT_CATALOG alignment)."""
        if amount < 0:
            raise InvalidFinanceResultError(
                "payment amount cannot be negative"
            )
        final_id = payment_id or PaymentId(str(uuid.uuid4()))
        now = paid_at or datetime.now(UTC)
        payment = Payment(
            id=final_id,
            tenant_id=tenant_id,
            invoice_id=invoice_id,
            amount=amount,
            method=method,
            reference=reference,
            paid_at=now,
        )
        payment.record_event(
            PaymentRecorded(
                aggregate_id=str(payment.id),
                aggregate_type="Payment",
                payment_id=str(payment.id),
                tenant_id=tenant_id,
                invoice_id=invoice_id,
                enrollment_id=enrollment_id,
                amount=amount,
                method=method.value,
                reference=reference,
                paid_at=now,
            )
        )
        return payment