from __future__ import annotations

from datetime import datetime

from app.application.command import Command


class CreateBillingAccountCommand(Command):
    def __init__(
        self,
        student_id: str,
        billing_contact_id: str | None = None,
        account_id: str | None = None,
    ) -> None:
        super().__init__()
        self.student_id = student_id
        self.billing_contact_id = billing_contact_id
        self.account_id = account_id


class CreatePaymentRequestCommand(Command):
    def __init__(
        self,
        billing_account_id: str,
        enrollment_id: str,
        group_id: str,
        period_start: datetime,
        period_end: datetime,
        due_date: datetime,
        line_item_fee_types: list[str],
        line_item_descriptions: list[str],
        line_item_amounts: list[float],
        line_item_quantities: list[int],
        study_contract_id: str | None = None,
    ) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.enrollment_id = enrollment_id
        self.group_id = group_id
        self.period_start = period_start
        self.period_end = period_end
        self.due_date = due_date
        self.line_item_fee_types = line_item_fee_types
        self.line_item_descriptions = line_item_descriptions
        self.line_item_amounts = line_item_amounts
        self.line_item_quantities = line_item_quantities
        self.study_contract_id = study_contract_id


class SendPaymentRequestCommand(Command):
    def __init__(self, billing_account_id: str, payment_request_id: str) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.payment_request_id = payment_request_id


class RecordPaymentCommand(Command):
    def __init__(
        self,
        billing_account_id: str,
        amount: float,
        method: str = "CASH",
        cash_session_id: str | None = None,
        received_by: str = "",
    ) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.amount = amount
        self.method = method
        self.cash_session_id = cash_session_id
        self.received_by = received_by


class AllocatePaymentCommand(Command):
    def __init__(
        self,
        billing_account_id: str,
        payment_id: str,
        payment_request_id: str,
        amount: float,
    ) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.payment_id = payment_id
        self.payment_request_id = payment_request_id
        self.amount = amount


class ApplyDiscountCommand(Command):
    def __init__(
        self,
        billing_account_id: str,
        payment_request_id: str,
        discount_type: str,
        discount_value: float,
        reason: str,
        authorized_by: str,
    ) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.payment_request_id = payment_request_id
        self.discount_type = discount_type
        self.discount_value = discount_value
        self.reason = reason
        self.authorized_by = authorized_by


class IssueRefundCommand(Command):
    def __init__(
        self,
        billing_account_id: str,
        payment_request_id: str,
        amount: float,
        refund_type: str,
        reason: str,
        authorized_by: str,
    ) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.payment_request_id = payment_request_id
        self.amount = amount
        self.refund_type = refund_type
        self.reason = reason
        self.authorized_by = authorized_by


class TransferCreditCommand(Command):
    def __init__(
        self,
        billing_account_id: str,
        target_billing_account_id: str,
        amount: float,
        authorized_by: str,
    ) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.target_billing_account_id = target_billing_account_id
        self.amount = amount
        self.authorized_by = authorized_by


class MarkPaymentRequestOverdueCommand(Command):
    def __init__(
        self, billing_account_id: str, payment_request_id: str
    ) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.payment_request_id = payment_request_id


class CancelPaymentRequestCommand(Command):
    def __init__(
        self, billing_account_id: str, payment_request_id: str
    ) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.payment_request_id = payment_request_id


class DeactivateBillingAccountCommand(Command):
    def __init__(self, billing_account_id: str) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id


class ReactivateBillingAccountCommand(Command):
    def __init__(self, billing_account_id: str) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id


class CloseBillingAccountCommand(Command):
    def __init__(self, billing_account_id: str) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id


class OpenCashSessionCommand(Command):
    def __init__(
        self,
        cashier_id: str,
        opening_balance: float = 0.0,
        session_id: str | None = None,
    ) -> None:
        super().__init__()
        self.cashier_id = cashier_id
        self.opening_balance = opening_balance
        self.session_id = session_id


class RecordCashMovementCommand(Command):
    def __init__(
        self,
        cash_session_id: str,
        movement_type: str,
        amount: float,
        payment_id: str | None = None,
        recorded_by: str = "",
        notes: str | None = None,
    ) -> None:
        super().__init__()
        self.cash_session_id = cash_session_id
        self.movement_type = movement_type
        self.amount = amount
        self.payment_id = payment_id
        self.recorded_by = recorded_by
        self.notes = notes


class CloseCashSessionCommand(Command):
    def __init__(
        self, cash_session_id: str, closing_balance: float
    ) -> None:
        super().__init__()
        self.cash_session_id = cash_session_id
        self.closing_balance = closing_balance


class AuditCashSessionCommand(Command):
    def __init__(
        self, cash_session_id: str, audited_by: str
    ) -> None:
        super().__init__()
        self.cash_session_id = cash_session_id
        self.audited_by = audited_by


class ReconcileCashSessionCommand(Command):
    def __init__(
        self, cash_session_id: str, reconciled_by: str
    ) -> None:
        super().__init__()
        self.cash_session_id = cash_session_id
        self.reconciled_by = reconciled_by
