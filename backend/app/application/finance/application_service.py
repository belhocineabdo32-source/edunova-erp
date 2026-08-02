from __future__ import annotations

from app.application.event_publisher import EventPublisher
from app.application.finance.dtos import BillingAccountDTO, CashSessionDTO
from app.application.finance.gateways import GroupPriceGateway
from app.application.unit_of_work import UnitOfWork
from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.finance.exceptions.finance_exceptions import (
    InvalidStateTransitionError,
)
from app.domains.finance.policies.billing_policy import BillingPolicy
from app.domains.finance.policies.cash_session_policy import CashSessionPolicy
from app.domains.finance.repositories.billing_account_repository import (
    BillingAccountRepository,
)
from app.domains.finance.repositories.cash_session_repository import (
    CashSessionRepository,
)
from app.domains.shared.result import Failure, Result


class FinanceApplicationService:
    def __init__(
        self,
        billing_account_repo: BillingAccountRepository,
        cash_session_repo: CashSessionRepository,
        group_price_gateway: GroupPriceGateway,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        billing_policy: BillingPolicy | None = None,
        cash_session_policy: CashSessionPolicy | None = None,
    ) -> None:
        self._ba_repo = billing_account_repo
        self._cs_repo = cash_session_repo
        self._group_price_gateway = group_price_gateway
        self._uow = uow
        self._event_publisher = event_publisher
        self._billing_policy = billing_policy or BillingPolicy()
        self._cs_policy = cash_session_policy or CashSessionPolicy()

    def generate_monthly_billing(
        self,
    ) -> Result[list[BillingAccountDTO], Failure]:
        raise NotImplementedError("Requires list_all on repository — deferred to FIN-006")

    def handle_enrollment_activated(
        self, student_id: str
    ) -> Result[BillingAccountDTO, Failure]:
        account = self._ba_repo.get_by_student(student_id)
        if account is None:
            account_id = self._ba_repo.next_id()
            account = BillingAccount(id=account_id, student_id=student_id)
            self._ba_repo.add(account)
        else:
            if account.status != "ACTIVE":
                try:
                    account.reactivate()
                except InvalidStateTransitionError as e:
                    return Result.failure(Failure(code="INVALID_STATE", message=str(e)))
                self._ba_repo.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(self._account_to_dto(account))

    def _account_to_dto(self, account: BillingAccount) -> BillingAccountDTO:
        from app.application.finance.handlers import _account_to_dto
        return _account_to_dto(account)

    def _session_to_dto(self, session: CashSession) -> CashSessionDTO:
        from app.application.finance.handlers import _session_to_dto
        return _session_to_dto(session)
