from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal

from app.domains.finance.entities.discount import Discount
from app.domains.finance.entities.invoice_line_item import InvoiceLineItem
from app.domains.finance.entities.payment import Payment
from app.domains.finance.entities.refund import Refund
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.finance.value_objects.money import Money


@dataclass
class Invoice:
    invoice_id: str
    student_id: str
    group_id: str
    enrollment_id: str
    issue_date: date
    due_date: date
    line_items: list[InvoiceLineItem] = field(default_factory=list)
    discounts: list[Discount] = field(default_factory=list)
    payments: list[Payment] = field(default_factory=list)
    refunds: list[Refund] = field(default_factory=list)
    status: InvoiceStatus = InvoiceStatus.DRAFT
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    notes: str = ""

    @property
    def subtotal(self) -> Money:
        if not self.line_items:
            return Money(amount=Decimal(0))
        currency = self.line_items[0].amount.currency
        total = sum((item.amount * item.quantity).amount for item in self.line_items)
        return Money(amount=Decimal(str(total)), currency=currency)

    @property
    def total_discounts(self) -> Money:
        subtotal = self.subtotal
        applied = subtotal
        for discount in self.discounts:
            applied = discount.apply_to(applied)
        return subtotal - applied

    @property
    def total(self) -> Money:
        subtotal = self.subtotal
        for discount in self.discounts:
            subtotal = discount.apply_to(subtotal)
        return subtotal

    @property
    def total_paid(self) -> Money:
        if not self.payments:
            return Money(amount=Decimal(0))
        currency = self.payments[0].amount.currency
        paid = sum(p.amount.amount for p in self.payments)
        return Money(amount=Decimal(str(paid)), currency=currency)

    @property
    def balance(self) -> Money:
        return self.total - self.total_paid

    def send(self) -> None:
        if self.status != InvoiceStatus.DRAFT:
            raise ValueError(f"Cannot send invoice in status {self.status}")
        self.status = InvoiceStatus.SENT

    def record_payment(self, payment: Payment) -> None:
        if self.status in {
            InvoiceStatus.PAID,
            InvoiceStatus.CANCELLED,
            InvoiceStatus.REFUNDED,
        }:
            raise ValueError(f"Cannot record payment in status {self.status}")
        self.payments.append(payment)
        if self.balance.is_zero() or self.balance.amount < 0:
            self.status = InvoiceStatus.PAID
        elif self.total_paid.is_positive():
            self.status = InvoiceStatus.PARTIALLY_PAID

    def mark_overdue(self) -> None:
        if self.status not in {InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID}:
            raise ValueError(f"Cannot mark overdue in status {self.status}")
        self.status = InvoiceStatus.OVERDUE

    def add_discount(self, discount: Discount) -> None:
        if self.status != InvoiceStatus.DRAFT:
            raise ValueError(f"Cannot add discount in status {self.status}")
        self.discounts.append(discount)

    def issue_refund(self, refund: Refund) -> None:
        if self.status not in {InvoiceStatus.PAID, InvoiceStatus.PARTIALLY_PAID}:
            raise ValueError(f"Cannot issue refund in status {self.status}")
        self.refunds.append(refund)
        self.status = InvoiceStatus.REFUNDED

    def cancel(self) -> None:
        if self.status in {InvoiceStatus.PAID, InvoiceStatus.REFUNDED}:
            raise ValueError(f"Cannot cancel invoice in status {self.status}")
        self.status = InvoiceStatus.CANCELLED
