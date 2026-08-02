from __future__ import annotations

from app.application.query import Query


class GetBillingAccountByIdQuery(Query):
    def __init__(self, billing_account_id: str) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id


class GetBillingAccountByStudentQuery(Query):
    def __init__(self, student_id: str) -> None:
        super().__init__()
        self.student_id = student_id


class GetCashSessionByIdQuery(Query):
    def __init__(self, cash_session_id: str) -> None:
        super().__init__()
        self.cash_session_id = cash_session_id


class GetActiveCashSessionByCashierQuery(Query):
    def __init__(self, cashier_id: str) -> None:
        super().__init__()
        self.cashier_id = cashier_id


class GetPaymentRequestQuery(Query):
    def __init__(
        self, billing_account_id: str, payment_request_id: str
    ) -> None:
        super().__init__()
        self.billing_account_id = billing_account_id
        self.payment_request_id = payment_request_id
