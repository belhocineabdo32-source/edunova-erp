from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from app.domains.finance.entities.discount import Discount
from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.entities.invoice_line_item import InvoiceLineItem
from app.domains.finance.entities.payment import Payment
from app.domains.finance.entities.refund import Refund
from app.domains.finance.entities.study_contract import StudyContract
from app.domains.finance.events.book_purchase_recorded import BookPurchaseRecorded
from app.domains.finance.events.contract_created import ContractCreated
from app.domains.finance.events.contract_signed import ContractSigned
from app.domains.finance.events.contract_terminated import ContractTerminated
from app.domains.finance.events.discount_applied import DiscountApplied
from app.domains.finance.events.invoice_created import InvoiceCreated
from app.domains.finance.events.invoice_overdue import InvoiceOverdue
from app.domains.finance.events.invoice_paid import InvoicePaid
from app.domains.finance.events.invoice_sent import InvoiceSent
from app.domains.finance.events.payment_recorded import PaymentRecorded
from app.domains.finance.events.refund_issued import RefundIssued
from app.domains.finance.exceptions.invalid_invoice_state import (
    InvalidInvoiceStateError,
)
from app.domains.finance.exceptions.payment_mismatch import PaymentMismatchError
from app.domains.finance.exceptions.refund_not_allowed import RefundNotAllowedError
from app.domains.finance.policies.billing_policy import BillingPolicy
from app.domains.finance.policies.discount_policy import DiscountPolicy
from app.domains.finance.policies.refund_policy import RefundPolicy
from app.domains.finance.repositories.finance_repository import FinanceRepository
from app.domains.finance.value_objects.discount_type import DiscountType
from app.domains.finance.value_objects.fee_type import FeeType
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.payment_method import PaymentMethod


class FinanceDomainService:
    def __init__(
        self,
        repository: FinanceRepository,
        billing_policy: BillingPolicy | None = None,
        discount_policy: DiscountPolicy | None = None,
        refund_policy: RefundPolicy | None = None,
    ) -> None:
        self._repo = repository
        self._billing_policy = billing_policy or BillingPolicy()
        self._discount_policy = discount_policy or DiscountPolicy()
        self._refund_policy = refund_policy or RefundPolicy()
        self._events: list[object] = []

    @property
    def events(self) -> list[object]:
        return list(self._events)

    def clear_events(self) -> None:
        self._events.clear()

    def handle_workflow_step(self, step_type: str, payload: dict) -> None:
        if step_type == "create_invoice":
            self.create_monthly_invoice(**payload)
        elif step_type == "send_invoice":
            self.send_invoice(**payload)
        elif step_type == "record_payment":
            self.record_payment(**payload)
        elif step_type == "apply_discount":
            self.apply_discount(**payload)
        elif step_type == "issue_refund":
            self.issue_refund(**payload)
        elif step_type == "create_contract":
            self.create_contract(**payload)
        elif step_type == "sign_contract":
            self.sign_contract(**payload)
        elif step_type == "terminate_contract":
            self.terminate_contract(**payload)
        elif step_type == "mark_overdue":
            self.mark_invoice_overdue(**payload)
        elif step_type == "record_book_purchase":
            self.record_book_purchase(**payload)
        else:
            raise ValueError(f"Unknown workflow step: {step_type}")

    def create_monthly_invoice(
        self,
        student_id: str,
        group_id: str,
        enrollment_id: str,
        monthly_fee: Money,
        period_year: int,
        period_month: int,
        book_fee: Money | None = None,
        issue_date: date | None = None,
    ) -> Invoice:
        invoice_date = issue_date or datetime.now(timezone.utc).date()
        due_date = self._billing_policy.calculate_due_date(invoice_date)
        line_items = [
            InvoiceLineItem(
                description=(f"Monthly Tuition - {period_year}-{period_month:02d}"),
                fee_type=FeeType.TUITION,
                amount=monthly_fee,
            )
        ]
        if book_fee and book_fee.is_positive():
            line_items.append(
                InvoiceLineItem(
                    description="Books & Materials",
                    fee_type=FeeType.BOOKS,
                    amount=book_fee,
                )
            )
        invoice = Invoice(
            invoice_id=str(uuid.uuid4()),
            student_id=student_id,
            group_id=group_id,
            enrollment_id=enrollment_id,
            issue_date=invoice_date,
            due_date=due_date,
            line_items=line_items,
        )
        self._repo.save_invoice(invoice)
        total = invoice.total
        self._events.append(
            InvoiceCreated(
                invoice_id=invoice.invoice_id,
                student_id=student_id,
                group_id=group_id,
                total_amount=float(total.amount),
                currency=total.currency,
            )
        )
        return invoice

    def send_invoice(self, invoice_id: str) -> None:
        invoice = self._repo.get_invoice(invoice_id)
        if not invoice:
            raise InvalidInvoiceStateError(f"Invoice {invoice_id} not found")
        invoice.send()
        self._repo.save_invoice(invoice)
        self._events.append(
            InvoiceSent(
                invoice_id=invoice_id,
                student_id=invoice.student_id,
            )
        )

    def record_payment(
        self,
        invoice_id: str,
        amount: Money,
        payment_method: PaymentMethod,
        recorded_by: str = "",
    ) -> Payment:
        invoice = self._repo.get_invoice(invoice_id)
        if not invoice:
            raise InvalidInvoiceStateError(f"Invoice {invoice_id} not found")
        payment = Payment(
            payment_id=str(uuid.uuid4()),
            invoice_id=invoice_id,
            amount=amount,
            payment_method=payment_method,
            recorded_by=recorded_by,
        )
        invoice.record_payment(payment)
        self._repo.save_invoice(invoice)
        self._events.append(
            PaymentRecorded(
                payment_id=payment.payment_id,
                invoice_id=invoice_id,
                amount=float(amount.amount),
                payment_method=payment_method,
            )
        )
        if invoice.status == InvoiceStatus.PAID:
            self._events.append(
                InvoicePaid(
                    invoice_id=invoice_id,
                    student_id=invoice.student_id,
                    total_paid=float(invoice.total_paid.amount),
                    currency=amount.currency,
                )
            )
        return payment

    def apply_discount(
        self,
        invoice_id: str,
        description: str,
        discount_value: float,
        discount_type: DiscountType,
        approved_by: str = "",
    ) -> Discount:
        invoice = self._repo.get_invoice(invoice_id)
        if not invoice:
            raise InvalidInvoiceStateError(f"Invoice {invoice_id} not found")
        if not self._discount_policy.validate_discount(discount_value, discount_type):
            raise ValueError(
                f"Invalid discount value {discount_value} for type {discount_type.value}"
            )
        discount = Discount(
            description=description,
            discount_type=discount_type,
            value=discount_value,
            approved_by=approved_by,
        )
        if discount_type == DiscountType.FIXED:
            currency = invoice.total.currency
            discount.fixed_amount = Money(
                amount=Decimal(str(discount_value)), currency=currency
            )
        invoice.add_discount(discount)
        self._repo.save_invoice(invoice)
        self._events.append(
            DiscountApplied(
                invoice_id=invoice_id,
                description=description,
                discount_value=discount_value,
            )
        )
        return discount

    def issue_refund(
        self,
        invoice_id: str,
        amount: Money | None = None,
        reason: str = "",
        approved_by: str = "",
    ) -> Refund:
        invoice = self._repo.get_invoice(invoice_id)
        if not invoice:
            raise InvalidInvoiceStateError(f"Invoice {invoice_id} not found")
        if not self._refund_policy.can_refund(invoice.status):
            raise RefundNotAllowedError(
                f"Cannot refund invoice in status {invoice.status.value}"
            )
        refund_amount = amount or self._refund_policy.calculate_full_refund(
            invoice.total_paid
        )
        if refund_amount.amount > invoice.total_paid.amount:
            raise PaymentMismatchError(
                f"Refund amount {refund_amount} exceeds total paid {invoice.total_paid}"
            )
        refund = Refund(
            refund_id=str(uuid.uuid4()),
            invoice_id=invoice_id,
            amount=refund_amount,
            reason=reason,
            approved_by=approved_by,
        )
        invoice.issue_refund(refund)
        self._repo.save_invoice(invoice)
        self._events.append(
            RefundIssued(
                refund_id=refund.refund_id,
                invoice_id=invoice_id,
                amount=float(refund_amount.amount),
                reason=reason,
            )
        )
        return refund

    def create_contract(
        self,
        student_id: str,
        guardian_id: str,
        group_id: str,
        enrollment_id: str,
        monthly_fee_amount: float,
        currency: str = "DZD",
    ) -> StudyContract:
        contract = StudyContract(
            contract_id=str(uuid.uuid4()),
            student_id=student_id,
            guardian_id=guardian_id,
            group_id=group_id,
            enrollment_id=enrollment_id,
            monthly_fee_amount=monthly_fee_amount,
            currency=currency,
        )
        self._repo.save_contract(contract)
        self._events.append(
            ContractCreated(
                contract_id=contract.contract_id,
                student_id=student_id,
                group_id=group_id,
                monthly_fee_amount=monthly_fee_amount,
                currency=currency,
            )
        )
        return contract

    def sign_contract(self, contract_id: str) -> None:
        contract = self._repo.get_contract(contract_id)
        if not contract:
            raise ValueError(f"Contract {contract_id} not found")
        contract.sign()
        self._repo.save_contract(contract)
        self._events.append(
            ContractSigned(
                contract_id=contract_id,
                student_id=contract.student_id,
                signed_at=contract.signed_at or datetime.now(timezone.utc),
            )
        )

    def terminate_contract(self, contract_id: str, reason: str) -> None:
        contract = self._repo.get_contract(contract_id)
        if not contract:
            raise ValueError(f"Contract {contract_id} not found")
        contract.terminate(reason)
        self._repo.save_contract(contract)
        self._events.append(
            ContractTerminated(
                contract_id=contract_id,
                student_id=contract.student_id,
                reason=reason,
                terminated_at=datetime.now(timezone.utc),
            )
        )

    def mark_invoice_overdue(self, invoice_id: str) -> None:
        invoice = self._repo.get_invoice(invoice_id)
        if not invoice:
            raise InvalidInvoiceStateError(f"Invoice {invoice_id} not found")
        invoice.mark_overdue()
        self._repo.save_invoice(invoice)
        self._events.append(
            InvoiceOverdue(
                invoice_id=invoice_id,
                student_id=invoice.student_id,
                balance=float(invoice.balance.amount),
                currency=invoice.balance.currency,
            )
        )

    def record_book_purchase(
        self,
        student_id: str,
        group_id: str,
        book_title: str,
        amount: Money,
        invoice_id: str | None = None,
    ) -> None:
        self._events.append(
            BookPurchaseRecorded(
                student_id=student_id,
                group_id=group_id,
                book_title=book_title,
                amount=float(amount.amount),
                currency=amount.currency,
            )
        )
