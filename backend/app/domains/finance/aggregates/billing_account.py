from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from app.domains.finance.entities.billing_contact import BillingContact
from app.domains.finance.entities.credit_transfer import CreditTransfer
from app.domains.finance.entities.financial_discount import FinancialDiscount
from app.domains.finance.entities.ledger_entry import LedgerEntry
from app.domains.finance.entities.payment import Payment
from app.domains.finance.entities.payment_allocation import PaymentAllocation
from app.domains.finance.entities.payment_request_line_item import (
    PaymentRequestLineItem,
)
from app.domains.finance.entities.refund import Refund
from app.domains.finance.events.credit_created import CreditCreated
from app.domains.finance.events.credit_transferred import CreditTransferred
from app.domains.finance.events.financial_discount_applied import (
    FinancialDiscountApplied,
)
from app.domains.finance.events.ledger_entry_recorded import LedgerEntryRecorded
from app.domains.finance.events.payment_allocation_recorded import (
    PaymentAllocationRecorded,
)
from app.domains.finance.events.payment_recorded import PaymentRecorded
from app.domains.finance.events.payment_request_created import PaymentRequestCreated
from app.domains.finance.events.payment_request_overdue import PaymentRequestOverdue
from app.domains.finance.events.payment_request_paid import PaymentRequestPaid
from app.domains.finance.events.payment_request_sent import PaymentRequestSent
from app.domains.finance.events.receipt_issued import ReceiptIssued
from app.domains.finance.events.refund_issued import RefundIssued
from app.domains.finance.events.refund_processed import RefundProcessed
from app.domains.finance.exceptions.finance_exceptions import (
    InvalidPaymentAllocationError,
    InvalidStateTransitionError,
    LedgerInvariantViolationError,
    OutstandingNegativeError,
    RefundLimitExceededError,
)
from app.domains.finance.value_objects.balance import Balance
from app.domains.finance.value_objects.billing_account_status import (
    BillingAccountStatus,
)
from app.domains.finance.value_objects.ledger_entry_type import LedgerEntryType
from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.finance.value_objects.payment_request_status import (
    PaymentRequestStatus,
)
from app.domains.finance.value_objects.refund_type import RefundType
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.concurrency_token import ConcurrencyToken


@dataclass(kw_only=True)
class PaymentRequestEntity:
    """A request for payment of fees owed, generated monthly per active enrollment."""

    payment_request_id: str
    enrollment_id: str
    study_contract_id: str | None = None
    group_id: str = ""
    period_start: datetime | None = None
    period_end: datetime | None = None
    due_date: datetime | None = None
    status: str = PaymentRequestStatus.DRAFT
    subtotal: Money = field(default_factory=Money.zero)
    discount_total: Money = field(default_factory=Money.zero)
    line_items: list[PaymentRequestLineItem] = field(default_factory=list)
    discounts: list[FinancialDiscount] = field(default_factory=list)
    allocations: list[PaymentAllocation] = field(default_factory=list)


def _sum_amount(items: list[object], attr: str = "amount") -> Decimal:
    total = Decimal(0)
    for item in items:
        val = getattr(item, attr, Decimal(0))
        if hasattr(val, "amount"):
            total += val.amount
        elif isinstance(val, Decimal):
            total += val
    return total


def _sum_money(items: list) -> Money:
    total = Decimal(0)
    for item in items:
        if hasattr(item, "amount") and hasattr(item.amount, "amount"):
            total += item.amount.amount
    return Money(amount=total)


@dataclass(kw_only=True)
class BillingAccount(AggregateRoot[str]):
    """Aggregate root representing the financial relationship with a student/guardian.
    Owns PaymentRequests, Payments, Refunds, CreditTransfers, and LedgerEntries.
    BR-FIN-001 to BR-FIN-038, INV-FIN-001 to INV-FIN-043.
    """

    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    student_id: str
    billing_contact_id: str | None = None
    status: str = BillingAccountStatus.ACTIVE
    billing_contact: BillingContact | None = None
    payment_requests: dict[str, PaymentRequestEntity] = field(default_factory=dict)
    payments: dict[str, Payment] = field(default_factory=dict)
    refunds: dict[str, Refund] = field(default_factory=dict)
    credit_transfers: dict[str, CreditTransfer] = field(default_factory=dict)
    ledger_entries: list[LedgerEntry] = field(default_factory=list)
    _receipt_counter: int = field(default=0, repr=False)

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    # --- Lifecycle ---

    def deactivate(self) -> None:
        if self.status != BillingAccountStatus.ACTIVE:
            raise InvalidStateTransitionError("BillingAccount", self.status, BillingAccountStatus.INACTIVE)
        for pr in self.payment_requests.values():
            if pr.status not in (PaymentRequestStatus.PAID, PaymentRequestStatus.CANCELLED, PaymentRequestStatus.REFUNDED):
                raise InvalidStateTransitionError("BillingAccount", self.status, BillingAccountStatus.INACTIVE)
        self.status = BillingAccountStatus.INACTIVE
        self._increment_version()

    def reactivate(self) -> None:
        if self.status != BillingAccountStatus.INACTIVE:
            raise InvalidStateTransitionError("BillingAccount", self.status, BillingAccountStatus.ACTIVE)
        self.status = BillingAccountStatus.ACTIVE
        self._increment_version()

    def close(self) -> None:
        if self.status != BillingAccountStatus.INACTIVE:
            raise InvalidStateTransitionError("BillingAccount", self.status, BillingAccountStatus.CLOSED)
        for pr in self.payment_requests.values():
            if pr.status == PaymentRequestStatus.OVERDUE:
                raise InvalidStateTransitionError("BillingAccount", self.status, BillingAccountStatus.CLOSED)
        self.status = BillingAccountStatus.CLOSED
        self._increment_version()

    # --- PaymentRequest ---

    def _compute_line_items_total(self, line_items: list[PaymentRequestLineItem]) -> Money:
        total = Decimal(0)
        for li in line_items:
            total += (li.amount * li.quantity).amount
        return Money(amount=total)

    def create_payment_request(
        self,
        enrollment_id: str,
        group_id: str,
        period_start: datetime,
        period_end: datetime,
        due_date: datetime,
        line_items: list[PaymentRequestLineItem],
        study_contract_id: str | None = None,
    ) -> str:
        if self.status != BillingAccountStatus.ACTIVE:
            raise InvalidStateTransitionError("BillingAccount", self.status, "create_payment_request")
        pr_id = str(uuid.uuid4())
        subtotal = self._compute_line_items_total(line_items)
        pr = PaymentRequestEntity(
            payment_request_id=pr_id,
            enrollment_id=enrollment_id,
            group_id=group_id,
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            subtotal=subtotal,
            line_items=line_items,
            study_contract_id=study_contract_id,
        )
        self.payment_requests[pr_id] = pr
        self._record_ledger_entry(LedgerEntryType.DEBIT, subtotal, f"PaymentRequest created {pr_id}", pr_id, "PaymentRequest")
        self._increment_version()
        self.record_event(
            PaymentRequestCreated(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                payment_request_id=pr_id,
                billing_account_id=self.id,
                enrollment_id=enrollment_id,
                group_id=group_id,
                period_start=period_start,
                period_end=period_end,
                due_date=due_date,
                subtotal=subtotal,
            )
        )
        return pr_id

    def add_line_item(self, payment_request_id: str, line_item: PaymentRequestLineItem) -> None:
        pr = self._get_pr(payment_request_id)
        if pr.status != PaymentRequestStatus.DRAFT:
            raise InvalidStateTransitionError("PaymentRequest", pr.status, "add_line_item")
        pr.line_items.append(line_item)
        pr.subtotal = self._compute_line_items_total(pr.line_items)
        self._increment_version()

    def send_payment_request(self, payment_request_id: str) -> None:
        pr = self._get_pr(payment_request_id)
        if not PaymentRequestStatus.can_transition(pr.status, PaymentRequestStatus.SENT):
            raise InvalidStateTransitionError("PaymentRequest", pr.status, PaymentRequestStatus.SENT)
        pr.status = PaymentRequestStatus.SENT
        self._increment_version()
        self.record_event(
            PaymentRequestSent(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                payment_request_id=payment_request_id,
                sent_at=datetime.now(timezone.utc),
            )
        )

    def _get_pr_balance(self, pr: PaymentRequestEntity) -> Money:
        total_allocated = Decimal(0)
        for a in pr.allocations:
            total_allocated += a.amount.amount
        total = pr.subtotal.amount - pr.discount_total.amount - total_allocated
        return Money(amount=total)

    def apply_discount(
        self,
        payment_request_id: str,
        discount: FinancialDiscount,
    ) -> None:
        pr = self._get_pr(payment_request_id)
        if pr.status not in (PaymentRequestStatus.DRAFT, PaymentRequestStatus.SENT):
            raise InvalidStateTransitionError("PaymentRequest", pr.status, "apply_discount")
        discount_amount = discount.calculate_discount_amount(pr.subtotal)
        new_discount_total = pr.discount_total + discount_amount
        if new_discount_total.amount > pr.subtotal.amount:
            raise LedgerInvariantViolationError("INV-FIN-007", "Discount total exceeds subtotal")
        pr.discounts.append(discount)
        pr.discount_total = new_discount_total
        self._increment_version()
        self.record_event(
            FinancialDiscountApplied(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                discount_id=discount.id,
                payment_request_id=payment_request_id,
                type=discount.type.value,
                value=discount.value,
                reason=discount.reason,
                authorized_by=discount.authorized_by,
                applied_at=discount.applied_at,
            )
        )

    def record_payment(
        self,
        amount: Money,
        method: PaymentMethod = PaymentMethod.CASH,
        cash_session_id: str | None = None,
        received_by: str = "",
    ) -> str:
        if not amount.is_positive():
            raise InvalidPaymentAllocationError("Payment amount must be positive")
        if method != PaymentMethod.CASH:
            raise InvalidPaymentAllocationError(f"Payment method {method.value} not supported in v1")
        payment_id = str(uuid.uuid4())
        receipt_number = self._generate_receipt_number()
        payment = Payment(
            id=payment_id,
            amount=amount,
            method=method,
            cash_session_id=cash_session_id,
            received_by=received_by,
            receipt_number=receipt_number,
        )
        self.payments[payment_id] = payment
        self._record_ledger_entry(LedgerEntryType.CREDIT, amount, f"Payment recorded {payment_id}", payment_id, "Payment")
        self._increment_version()
        self.record_event(
            PaymentRecorded(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                payment_id=payment_id,
                billing_account_id=self.id,
                amount=amount,
                method=method.value,
                cash_session_id=cash_session_id,
                received_by=received_by,
                received_at=payment.received_at,
            )
        )
        self.record_event(
            ReceiptIssued(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                receipt_number=receipt_number,
                payment_id=payment_id,
                billing_account_id=self.id,
                amount=amount,
                issued_at=payment.received_at,
            )
        )
        return payment_id

    def _get_payment_allocated(self, payment_id: str) -> Decimal:
        total = Decimal(0)
        for pr_entity in self.payment_requests.values():
            for a in pr_entity.allocations:
                if a.payment_id == payment_id:
                    total += a.amount.amount
        return total

    def allocate_payment(
        self,
        payment_id: str,
        payment_request_id: str,
        amount: Money,
    ) -> None:
        payment = self.payments.get(payment_id)
        if not payment:
            raise InvalidPaymentAllocationError(f"Payment {payment_id} not found")
        pr = self._get_pr(payment_request_id)
        if pr.status in (PaymentRequestStatus.CANCELLED, PaymentRequestStatus.REFUNDED, PaymentRequestStatus.PAID):
            raise InvalidStateTransitionError("PaymentRequest", pr.status, "allocate_payment")
        total_allocated = Decimal(0)
        for a in pr.allocations:
            total_allocated += a.amount.amount
        balance = pr.subtotal.amount - pr.discount_total.amount - total_allocated
        if amount.amount > balance:
            raise InvalidPaymentAllocationError("Allocation exceeds PaymentRequest balance")
        payment_allocated = self._get_payment_allocated(payment_id)
        if payment_allocated + amount.amount > payment.amount.amount:
            raise InvalidPaymentAllocationError("Allocation exceeds Payment amount (INV-FIN-003)")
        allocation_id = str(uuid.uuid4())
        allocation = PaymentAllocation(
            id=allocation_id,
            payment_id=payment_id,
            amount=amount,
        )
        pr.allocations.append(allocation)
        new_total_allocated = total_allocated + amount.amount
        remaining = pr.subtotal.amount - pr.discount_total.amount - new_total_allocated
        if remaining <= Decimal(0):
            pr.status = PaymentRequestStatus.PAID
            self.record_event(
                PaymentRequestPaid(
                    aggregate_id=self.id,
                    aggregate_type="BillingAccount",
                    payment_request_id=payment_request_id,
                    paid_at=datetime.now(timezone.utc),
                    paid_amount=amount,
                    method=payment.method.value,
                )
            )
        elif pr.status == PaymentRequestStatus.SENT:
            pr.status = PaymentRequestStatus.PARTIALLY_PAID
        self._increment_version()
        self.record_event(
            PaymentAllocationRecorded(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                allocation_id=allocation_id,
                payment_id=payment_id,
                payment_request_id=payment_request_id,
                amount=amount,
                allocated_at=allocation.allocated_at,
            )
        )

    def cancel_payment_request(self, payment_request_id: str) -> None:
        pr = self._get_pr(payment_request_id)
        if not PaymentRequestStatus.can_transition(pr.status, PaymentRequestStatus.CANCELLED):
            raise InvalidStateTransitionError("PaymentRequest", pr.status, PaymentRequestStatus.CANCELLED)
        if pr.status == PaymentRequestStatus.PAID:
            balance = self._get_pr_balance(pr)
            if not balance.is_zero():
                raise InvalidStateTransitionError("PaymentRequest", pr.status, "Cancel requires zero balance")
        pr.status = PaymentRequestStatus.CANCELLED
        self._increment_version()

    def mark_payment_request_overdue(self, payment_request_id: str) -> None:
        pr = self._get_pr(payment_request_id)
        if not PaymentRequestStatus.can_transition(pr.status, PaymentRequestStatus.OVERDUE):
            raise InvalidStateTransitionError("PaymentRequest", pr.status, PaymentRequestStatus.OVERDUE)
        balance = self._get_pr_balance(pr)
        if balance.amount <= Decimal(0):
            raise OutstandingNegativeError(f"Cannot mark overdue: balance is {balance.amount}")
        if pr.due_date and pr.due_date > datetime.now(timezone.utc):
            raise InvalidStateTransitionError("PaymentRequest", pr.status, "Due date not passed")
        pr.status = PaymentRequestStatus.OVERDUE
        self._increment_version()
        self.record_event(
            PaymentRequestOverdue(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                payment_request_id=payment_request_id,
                due_date=pr.due_date or datetime.now(timezone.utc),
                outstanding_balance=balance,
                overdue_at=datetime.now(timezone.utc),
            )
        )

    def issue_refund(
        self,
        payment_request_id: str,
        amount: Money,
        refund_type: RefundType,
        reason: str,
        authorized_by: str,
    ) -> str:
        pr = self._get_pr(payment_request_id)
        if pr.status != PaymentRequestStatus.PAID:
            raise InvalidStateTransitionError("PaymentRequest", pr.status, "issue_refund")
        total_paid = Decimal(0)
        for a in pr.allocations:
            total_paid += a.amount.amount
        if amount.amount > total_paid:
            raise RefundLimitExceededError(amount.amount, total_paid)
        if not authorized_by:
            raise LedgerInvariantViolationError("INV-FIN-018", "Refund requires authorization")
        refund_id = str(uuid.uuid4())
        refund = Refund(
            id=refund_id,
            amount=amount,
            type=refund_type,
            reason=reason,
            authorized_by=authorized_by,
        )
        self.refunds[refund_id] = refund
        pr.status = PaymentRequestStatus.REFUNDED
        description = f"Refund issued for PaymentRequest {payment_request_id}"
        entry_type = LedgerEntryType.DEBIT if refund_type == RefundType.CASH_RETURN else LedgerEntryType.CREDIT
        self._record_ledger_entry(entry_type, amount, description, refund_id, "Refund")
        self._increment_version()
        self.record_event(
            RefundIssued(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                refund_id=refund_id,
                billing_account_id=self.id,
                payment_request_id=payment_request_id,
                amount=amount,
                type=refund_type.value,
                reason=reason,
                authorized_by=authorized_by,
                processed_at=refund.processed_at,
            )
        )
        self.record_event(
            RefundProcessed(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                refund_id=refund_id,
                enrollment_id=pr.enrollment_id,
                amount=amount,
                type=refund_type.value,
            )
        )
        if refund_type == RefundType.CREDIT:
            self.record_event(
                CreditCreated(
                    aggregate_id=self.id,
                    aggregate_type="BillingAccount",
                    billing_account_id=self.id,
                    amount=amount,
                    source="REFUND_CREDIT",
                    created_at=refund.processed_at,
                )
            )
        return refund_id

    def transfer_credit(
        self,
        target_billing_account_id: str,
        amount: Money,
        authorized_by: str,
    ) -> str:
        if not authorized_by:
            raise LedgerInvariantViolationError("INV-FIN-018", "Credit transfer requires authorization")
        available = self.get_derived_credit()
        if amount.amount > available.amount:
            raise LedgerInvariantViolationError("INV-FIN-014", f"Insufficient credit: {amount.amount} > {available.amount}")
        transfer_id = str(uuid.uuid4())
        transfer = CreditTransfer(
            id=transfer_id,
            target_billing_account_id=target_billing_account_id,
            amount=amount,
            authorized_by=authorized_by,
        )
        self.credit_transfers[transfer_id] = transfer
        self._record_ledger_entry(LedgerEntryType.DEBIT, amount, f"Credit transfer out {transfer_id}", transfer_id, "CreditTransfer")
        self._increment_version()
        self.record_event(
            CreditTransferred(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                credit_transfer_id=transfer_id,
                source_billing_account_id=self.id,
                target_billing_account_id=target_billing_account_id,
                amount=amount,
                authorized_by=authorized_by,
                transferred_at=transfer.transferred_at,
            )
        )
        return transfer_id

    # --- Balance Derivation (Ledger SSoT) ---

    def get_derived_balance(self) -> Balance:
        debit_total = Decimal(0)
        credit_total = Decimal(0)
        for e in self.ledger_entries:
            if e.entry_type == LedgerEntryType.DEBIT:
                debit_total += e.amount.amount
            elif e.entry_type == LedgerEntryType.CREDIT:
                credit_total += e.amount.amount
        return Balance(amount=debit_total - credit_total)

    def get_derived_outstanding(self) -> Money:
        now = datetime.now(timezone.utc)
        total = Decimal(0)
        for pr in self.payment_requests.values():
            if pr.status in (PaymentRequestStatus.SENT, PaymentRequestStatus.PARTIALLY_PAID, PaymentRequestStatus.OVERDUE):
                if pr.due_date and pr.due_date < now:
                    balance = self._get_pr_balance(pr)
                    if balance.amount > 0:
                        total += balance.amount
        return Money(amount=total)

    def get_derived_credit(self) -> Money:
        credit_total = Decimal(0)
        for e in self.ledger_entries:
            if e.entry_type == LedgerEntryType.CREDIT and e.reference_type in ("Payment",):
                credit_total += e.amount.amount
        debit_from_refund = Decimal(0)
        for e in self.ledger_entries:
            if e.entry_type == LedgerEntryType.DEBIT and e.reference_type in ("Refund",):
                debit_from_refund += e.amount.amount
        transfers_out = Decimal(0)
        for t in self.credit_transfers.values():
            transfers_out += t.amount.amount
        result = credit_total - debit_from_refund - transfers_out
        if result < Decimal(0):
            return Money(amount=Decimal(0))
        return Money(amount=result)

    # --- Internal ---

    def _get_pr(self, payment_request_id: str) -> PaymentRequestEntity:
        pr = self.payment_requests.get(payment_request_id)
        if not pr:
            raise ValueError(f"PaymentRequest {payment_request_id} not found")
        return pr

    def _record_ledger_entry(
        self,
        entry_type: LedgerEntryType,
        amount: Money,
        description: str,
        reference_id: str | None = None,
        reference_type: str | None = None,
    ) -> str:
        entry_id = str(uuid.uuid4())
        entry = LedgerEntry(
            id=entry_id,
            entry_type=entry_type,
            amount=amount,
            description=description,
            reference_id=reference_id,
            reference_type=reference_type,
        )
        self.ledger_entries.append(entry)
        self.record_event(
            LedgerEntryRecorded(
                aggregate_id=self.id,
                aggregate_type="BillingAccount",
                entry_id=entry_id,
                billing_account_id=self.id,
                entry_type=entry_type.value,
                amount=amount,
                description=description,
                reference_id=reference_id,
                reference_type=reference_type,
                recorded_at=entry.recorded_at,
                balance_after=self.get_derived_balance(),
            )
        )
        return entry_id

    def _generate_receipt_number(self) -> str:
        self._receipt_counter += 1
        now = datetime.now(timezone.utc)
        return f"RCP-{now.strftime('%Y%m')}-{self._receipt_counter:05d}"
