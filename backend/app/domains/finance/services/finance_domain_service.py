from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.finance.entities.payment_request_line_item import (
    PaymentRequestLineItem,
)
from app.domains.finance.policies.billing_policy import BillingPolicy
from app.domains.finance.policies.cash_session_policy import CashSessionPolicy
from app.domains.finance.repositories.billing_account_repository import (
    BillingAccountRepository,
)
from app.domains.finance.repositories.cash_session_repository import (
    CashSessionRepository,
)
from app.domains.finance.value_objects.fee_type import FeeType
from app.domains.finance.value_objects.money import Money


class FinanceDomainService:
    """Orchestrates multi-entity workflows that cross entity boundaries within BillingAccount.
    BR-FIN-002, BR-FIN-035, BR-FIN-036.
    """

    def __init__(
        self,
        billing_account_repo: BillingAccountRepository,
        cash_session_repo: CashSessionRepository | None = None,
        billing_policy: BillingPolicy | None = None,
        cash_session_policy: CashSessionPolicy | None = None,
    ) -> None:
        self._ba_repo = billing_account_repo
        self._cs_repo = cash_session_repo
        self._billing_policy = billing_policy or BillingPolicy()
        self._cs_policy = cash_session_policy or CashSessionPolicy()
        self._events: list[object] = []

    @property
    def events(self) -> list[object]:
        return list(self._events)

    def clear_events(self) -> None:
        self._events.clear()

    def generate_monthly_payment_requests(
        self,
        active_accounts: list[BillingAccount],
        group_prices: dict[str, Money],
    ) -> list[BillingAccount]:
        now = datetime.now(timezone.utc)
        updated_accounts: list[BillingAccount] = []
        for account in active_accounts:
            for pr in list(account.payment_requests.values()):
                if pr.status in ("SENT", "PARTIALLY_PAID", "OVERDUE"):
                    continue
            period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if period_start.month == 12:
                period_end = period_start.replace(year=period_start.year + 1, month=1)
            else:
                period_end = period_start.replace(month=period_start.month + 1)
            due_date = self._billing_policy.calculate_due_date(now)
            line_items: list[PaymentRequestLineItem] = []
            if account.student_id in group_prices:
                price = group_prices[account.student_id]
                line_items.append(
                    PaymentRequestLineItem(
                        id="",
                        fee_type=FeeType.TUITION,
                        description=f"Monthly Tuition {period_start.strftime('%Y-%m')}",
                        amount=price,
                    )
                )
            if line_items:
                account.create_payment_request(
                    enrollment_id="",
                    group_id="",
                    period_start=period_start,
                    period_end=period_end,
                    due_date=due_date,
                    line_items=line_items,
                )
                updated_accounts.append(account)
        return updated_accounts

    def handle_enrollment_activated(self, student_id: str) -> BillingAccount:
        account = self._ba_repo.get_by_student(student_id)
        if not account:
            from app.domains.finance.aggregates.billing_account import BillingAccount
            account = BillingAccount(id="", student_id=student_id)
        return account

    def calculate_pro_rated_amount(
        self,
        full_amount: Money,
        remaining_days: int,
    ) -> Money:
        factor = Decimal(str(remaining_days / self._billing_policy.billing_period_days))
        return Money(amount=full_amount.amount * factor)

    def handle_workflow_step(self, step_type: str, payload: dict) -> None:
        handlers = {
            "create_payment_request": self._handle_create_payment_request,
            "record_payment": self._handle_record_payment,
            "apply_discount": self._handle_apply_discount,
            "issue_refund": self._handle_issue_refund,
            "mark_overdue": self._handle_mark_overdue,
            "close_cash_session": self._handle_close_cash_session,
        }
        handler = handlers.get(step_type)
        if not handler:
            raise ValueError(f"Unknown workflow step: {step_type}")
        handler(**payload)

    def _handle_create_payment_request(self, **kwargs: object) -> None:
        account_id = str(kwargs.get("billing_account_id", ""))
        account = self._ba_repo.get_by_id(account_id)
        if not account:
            raise ValueError(f"BillingAccount {account_id} not found")

    def _handle_record_payment(self, **kwargs: object) -> None:
        account_id = str(kwargs.get("billing_account_id", ""))
        account = self._ba_repo.get_by_id(account_id)
        if not account:
            raise ValueError(f"BillingAccount {account_id} not found")

    def _handle_apply_discount(self, **kwargs: object) -> None:
        account_id = str(kwargs.get("billing_account_id", ""))
        account = self._ba_repo.get_by_id(account_id)
        if not account:
            raise ValueError(f"BillingAccount {account_id} not found")

    def _handle_issue_refund(self, **kwargs: object) -> None:
        account_id = str(kwargs.get("billing_account_id", ""))
        account = self._ba_repo.get_by_id(account_id)
        if not account:
            raise ValueError(f"BillingAccount {account_id} not found")

    def _handle_mark_overdue(self, **kwargs: object) -> None:
        account_id = str(kwargs.get("billing_account_id", ""))
        account = self._ba_repo.get_by_id(account_id)
        if not account:
            raise ValueError(f"BillingAccount {account_id} not found")

    def _handle_close_cash_session(self, **kwargs: object) -> None:
        session_id = str(kwargs.get("session_id", ""))
        session = self._cs_repo.get_by_id(session_id) if self._cs_repo else None
        if not session:
            raise ValueError(f"CashSession {session_id} not found")
