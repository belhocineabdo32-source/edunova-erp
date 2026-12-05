from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.domains.finance.events.billing_account_payment_recorded import (
    BillingAccountPaymentRecorded,
)
from app.domains.finance.events.payment_recorded import PaymentRecorded
from app.domains.finance.exceptions import InvalidFinanceResultError
from app.domains.finance.identifiers import PaymentId
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class Payment(AggregateRoot[PaymentId]):
    """Production-aligned Payment aggregate (ADR-035 §4; ADR-049 §3.3).

    Tenant-by-construction (R-1): ``tenant_id`` on every row.

    Exactly one anchor is carried (ADR-049 ``I-1``):

    * ``invoice_id`` — an invoice payment. It reduces that invoice's
      balance through ``Invoice.apply_payment`` (the pre-ADR-049
      behaviour, unchanged).
    * ``billing_account_id`` — an account payment. It changes NO invoice
      balance or status (``I-2``); the money becomes derived account
      credit until it is allocated (ADR-050).

    The XOR is enforced by the aggregate factories here and by the
    database constraint ``ck_payment_single_anchor``.
    """

    tenant_id: str
    amount: Decimal
    method: PaymentMethod
    invoice_id: str | None = None
    billing_account_id: str | None = None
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
        """Create an invoice payment (RecordPayment).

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
        if not invoice_id:
            raise InvalidFinanceResultError(
                "an invoice payment requires invoice_id"
            )
        final_id = payment_id or PaymentId(str(uuid.uuid4()))
        now = paid_at or datetime.now(UTC)
        payment = Payment(
            id=final_id,
            tenant_id=tenant_id,
            invoice_id=invoice_id,
            billing_account_id=None,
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

    @staticmethod
    def record_for_account(
        *,
        tenant_id: str,
        billing_account_id: str,
        amount: Decimal,
        method: PaymentMethod,
        reference: str | None = None,
        paid_at: datetime | None = None,
        payment_id: PaymentId | None = None,
    ) -> Payment:
        """Record money against a billing account (ADR-049 D-1 / §3.3).

        No invoice is named, so no invoice balance moves (``I-2``). The
        event is ``BillingAccountPaymentRecorded`` — a separate event, so
        the invoice-bound ``PaymentRecorded`` contract is untouched
        (ADR-049 §7)."""
        if amount <= 0:
            raise InvalidFinanceResultError(
                "account payment amount must be positive"
            )
        if not billing_account_id:
            raise InvalidFinanceResultError(
                "an account payment requires billing_account_id"
            )
        final_id = payment_id or PaymentId(str(uuid.uuid4()))
        now = paid_at or datetime.now(UTC)
        payment = Payment(
            id=final_id,
            tenant_id=tenant_id,
            invoice_id=None,
            billing_account_id=billing_account_id,
            amount=amount,
            method=method,
            reference=reference,
            paid_at=now,
        )
        payment.record_event(
            BillingAccountPaymentRecorded(
                aggregate_id=str(payment.id),
                aggregate_type="Payment",
                payment_id=str(payment.id),
                billing_account_id=billing_account_id,
                tenant_id=tenant_id,
                amount=amount,
                method=method.value,
                reference=reference,
                paid_at=now,
            )
        )
        return payment
