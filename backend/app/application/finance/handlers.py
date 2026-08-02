from __future__ import annotations

from decimal import Decimal

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.finance.commands import (
    AllocatePaymentCommand,
    ApplyDiscountCommand,
    AuditCashSessionCommand,
    CancelPaymentRequestCommand,
    CloseBillingAccountCommand,
    CloseCashSessionCommand,
    CreateBillingAccountCommand,
    CreatePaymentRequestCommand,
    DeactivateBillingAccountCommand,
    IssueRefundCommand,
    MarkPaymentRequestOverdueCommand,
    OpenCashSessionCommand,
    ReactivateBillingAccountCommand,
    ReconcileCashSessionCommand,
    RecordCashMovementCommand,
    RecordPaymentCommand,
    SendPaymentRequestCommand,
    TransferCreditCommand,
)
from app.application.finance.dtos import (
    BillingAccountDTO,
    CashMovementDTO,
    CashSessionDTO,
    CreditTransferDTO,
    FinancialDiscountDTO,
    LedgerEntryDTO,
    LineItemDTO,
    PaymentAllocationDTO,
    PaymentDTO,
    PaymentRequestDTO,
    PaymentResultDTO,
    RefundDTO,
)
from app.application.finance.queries import (
    GetActiveCashSessionByCashierQuery,
    GetBillingAccountByIdQuery,
    GetBillingAccountByStudentQuery,
    GetCashSessionByIdQuery,
    GetPaymentRequestQuery,
)
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.finance.entities.financial_discount import FinancialDiscount
from app.domains.finance.entities.payment_request_line_item import (
    PaymentRequestLineItem,
)
from app.domains.finance.exceptions.finance_exceptions import (
    CashSessionClosedError,
    InvalidPaymentAllocationError,
    InvalidStateTransitionError,
    LedgerInvariantViolationError,
    OutstandingNegativeError,
    RefundLimitExceededError,
)
from app.domains.finance.policies.cash_session_policy import CashSessionPolicy
from app.domains.finance.policies.discount_policy import DiscountPolicy
from app.domains.finance.repositories.billing_account_repository import (
    BillingAccountRepository,
)
from app.domains.finance.repositories.cash_session_repository import (
    CashSessionRepository,
)
from app.domains.finance.value_objects.balance import Balance
from app.domains.finance.value_objects.cash_movement_type import CashMovementType
from app.domains.finance.value_objects.discount_type import DiscountType
from app.domains.finance.value_objects.fee_type import FeeType
from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.finance.value_objects.refund_type import RefundType
from app.domains.shared.current_user import AnonymousIdentity, ICurrentUser
from app.domains.shared.result import Failure, Result

_ANONYMOUS_USER = AnonymousIdentity()


def _d2f(val: object) -> float:
    """Convert Decimal or Money or Balance to float."""
    if isinstance(val, (Money, Balance)):
        return float(str(val.amount))
    return float(str(val))


def _to_line_item_dto(li: PaymentRequestLineItem) -> LineItemDTO:
    return LineItemDTO(
        fee_type=li.fee_type.value if hasattr(li.fee_type, "value") else li.fee_type,
        description=li.description,
        amount=_d2f(li.amount),
        quantity=li.quantity,
    )


def _to_discount_dto(d: FinancialDiscount) -> FinancialDiscountDTO:
    return FinancialDiscountDTO(
        discount_id=d.id,
        type=d.type.value if hasattr(d.type, "value") else d.type,
        value=d.value if isinstance(d.value, float) else _d2f(d.value),
        reason=d.reason,
        authorized_by=d.authorized_by,
        applied_at=d.applied_at,
    )


def _to_payment_request_dto(pr: object) -> PaymentRequestDTO:
    from app.domains.finance.aggregates.billing_account import PaymentRequestEntity
    if not isinstance(pr, PaymentRequestEntity):
        return PaymentRequestDTO(id="", enrollment_id="", group_id="")
    return PaymentRequestDTO(
        id=pr.payment_request_id,
        enrollment_id=pr.enrollment_id,
        group_id=pr.group_id,
        period_start=pr.period_start,
        period_end=pr.period_end,
        due_date=pr.due_date,
        status=pr.status,
        subtotal=_d2f(pr.subtotal),
        discount_total=_d2f(pr.discount_total),
        line_items=[_to_line_item_dto(li) for li in pr.line_items],
        discounts=[_to_discount_dto(d) for d in pr.discounts],
        allocations=[
            PaymentAllocationDTO(
                allocation_id=a.id,
                payment_id=a.payment_id,
                amount=_d2f(a.amount),
                allocated_at=a.allocated_at,
            )
            for a in pr.allocations
        ],
    )


def _account_to_dto(account: BillingAccount) -> BillingAccountDTO:
    return BillingAccountDTO(
        id=account.id,
        student_id=account.student_id,
        status=account.status,
        derived_balance=_d2f(account.get_derived_balance()),
        derived_outstanding=_d2f(account.get_derived_outstanding()),
        derived_credit=_d2f(account.get_derived_credit()),
        payment_requests=[_to_payment_request_dto(pr) for pr in account.payment_requests.values()],
        payments=[
            PaymentDTO(
                id=p.id,
                amount=_d2f(p.amount),
                method=p.method.value if hasattr(p.method, "value") else p.method,
                received_by=p.received_by,
                received_at=p.received_at,
                receipt_number=p.receipt_number,
            )
            for p in account.payments.values()
        ],
        refunds=[
            RefundDTO(
                id=r.id,
                amount=_d2f(r.amount),
                type=r.type.value if hasattr(r.type, "value") else r.type,
                reason=r.reason,
                authorized_by=r.authorized_by,
                processed_at=r.processed_at,
            )
            for r in account.refunds.values()
        ],
        credit_transfers=[
            CreditTransferDTO(
                id=ct.id,
                target_billing_account_id=ct.target_billing_account_id,
                amount=_d2f(ct.amount),
                authorized_by=ct.authorized_by,
                transferred_at=ct.transferred_at,
            )
            for ct in account.credit_transfers.values()
        ],
        ledger_entries=[
            LedgerEntryDTO(
                id=e.id,
                entry_type=e.entry_type.value if hasattr(e.entry_type, "value") else e.entry_type,
                amount=_d2f(e.amount),
                description=e.description,
                reference_id=e.reference_id,
                reference_type=e.reference_type,
                recorded_at=e.recorded_at,
            )
            for e in account.ledger_entries
        ],
    )


def _session_to_dto(session: CashSession) -> CashSessionDTO:
    return CashSessionDTO(
        id=session.id,
        cashier_id=session.cashier_id,
        status=session.status,
        opening_balance=_d2f(session.opening_balance),
        closing_balance=_d2f(session.closing_balance) if session.closing_balance else None,
        opened_at=session.opened_at,
        closed_at=session.closed_at,
        expected_balance=_d2f(session.expected_balance()),
        variance=_d2f(session.calculate_variance()),
        movements=[
            CashMovementDTO(
                id=m.id,
                type=m.type.value if hasattr(m.type, "value") else m.type,
                amount=_d2f(m.amount),
                payment_id=m.payment_id,
                recorded_at=m.recorded_at,
                recorded_by=m.recorded_by,
                notes=m.notes,
            )
            for m in session.movements
        ],
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidStateTransitionError):
        return Failure(code="INVALID_STATE", message=str(e))
    if isinstance(e, InvalidPaymentAllocationError):
        return Failure(code="INVALID_ALLOCATION", message=str(e))
    if isinstance(e, LedgerInvariantViolationError):
        return Failure(code="INVARIANT_VIOLATION", message=str(e))
    if isinstance(e, RefundLimitExceededError):
        return Failure(code="REFUND_LIMIT_EXCEEDED", message=str(e))
    if isinstance(e, OutstandingNegativeError):
        return Failure(code="OUTSTANDING_NEGATIVE", message=str(e))
    if isinstance(e, CashSessionClosedError):
        return Failure(code="SESSION_CLOSED", message=str(e))
    if isinstance(e, ValueError):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _get_or_fail(repo, entity_id: str, entity_type: str):
    entity = repo.get_by_id(entity_id)
    if entity is None:
        return None, Failure(
            code="NOT_FOUND",
            message=f"{entity_type} {entity_id} not found",
        )
    return entity, None


def _actor(command_value: str, current_user: ICurrentUser) -> str:
    """Resolve the acting user for an audit field.

    The command value wins when explicitly provided; otherwise the actor is
    derived from the injected ICurrentUser. Falls back to an empty string for
    anonymous access, preserving prior behavior.
    """
    if command_value:
        return command_value
    user_id = current_user.user_id
    return str(user_id) if user_id is not None else ""


# --- BillingAccount Command Handlers ---


class CreateBillingAccountHandler(
    CommandHandler[CreateBillingAccountCommand, Result[BillingAccountDTO, Failure]]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateBillingAccountCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account_id = command.account_id or self._repository.next_id()
        account = BillingAccount(
            id=account_id,
            student_id=command.student_id,
            billing_contact_id=command.billing_contact_id,
        )
        self._repository.add(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class CreatePaymentRequestHandler(
    CommandHandler[CreatePaymentRequestCommand, Result[BillingAccountDTO, Failure]]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreatePaymentRequestCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)

        if len(command.line_item_fee_types) != len(command.line_item_descriptions):
            return Result.failure(Failure(code="VALIDATION", message="Line item arrays must have same length"))
        line_items = [
            PaymentRequestLineItem(
                id=self._repository.next_id(),
                fee_type=FeeType(ft),
                description=desc,
                amount=Money(amount=Decimal(str(amt))),
                quantity=qty,
            )
            for ft, desc, amt, qty in zip(
                command.line_item_fee_types,
                command.line_item_descriptions,
                command.line_item_amounts,
                command.line_item_quantities,
            )
        ]

        try:
            account.create_payment_request(
                enrollment_id=command.enrollment_id,
                group_id=command.group_id,
                period_start=command.period_start,
                period_end=command.period_end,
                due_date=command.due_date,
                line_items=line_items,
                study_contract_id=command.study_contract_id,
            )
        except (InvalidStateTransitionError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class SendPaymentRequestHandler(
    CommandHandler[SendPaymentRequestCommand, Result[BillingAccountDTO, Failure]]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: SendPaymentRequestCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        try:
            account.send_payment_request(command.payment_request_id)
        except (InvalidStateTransitionError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class RecordPaymentHandler(
    CommandHandler[RecordPaymentCommand, Result[PaymentResultDTO, Failure]]
):
    def __init__(
        self,
        billing_account_repository: BillingAccountRepository,
        cash_session_repository: CashSessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._ba_repo = billing_account_repository
        self._cs_repo = cash_session_repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._current_user = current_user

    def handle(
        self, command: RecordPaymentCommand
    ) -> Result[PaymentResultDTO, Failure]:
        account, failure = _get_or_fail(self._ba_repo, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)

        received_by = _actor(command.received_by, self._current_user)

        try:
            payment_id = account.record_payment(
                amount=Money(amount=Decimal(str(command.amount))),
                method=PaymentMethod(command.method),
                cash_session_id=command.cash_session_id,
                received_by=received_by,
            )
        except (InvalidPaymentAllocationError, InvalidStateTransitionError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))

        if command.cash_session_id:
            session, cs_failure = _get_or_fail(self._cs_repo, command.cash_session_id, "CashSession")
            if cs_failure:
                return Result.failure(cs_failure)
            try:
                session.record_movement(
                    type=CashMovementType.PAYMENT_RECEIVED,
                    amount=Money(amount=Decimal(str(command.amount))),
                    payment_id=payment_id,
                    recorded_by=received_by,
                )
            except (CashSessionClosedError, ValueError) as e:
                return Result.failure(_handle_domain_error(e))
            self._cs_repo.update(session)
            session_events = session.pull_events()
        else:
            session_events = []

        self._ba_repo.update(account)
        self._uow.commit()
        combined_events = account.pull_events() + session_events
        self._event_publisher.publish_many(combined_events)

        receipt_number = ""
        for p in account.payments.values():
            if p.id == payment_id:
                receipt_number = p.receipt_number
                break

        return Result.success(
            PaymentResultDTO(
                payment_id=payment_id,
                receipt_number=receipt_number,
                billing_account_id=command.billing_account_id,
            )
        )


class AllocatePaymentHandler(
    CommandHandler[AllocatePaymentCommand, Result[BillingAccountDTO, Failure]]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: AllocatePaymentCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        try:
            account.allocate_payment(
                payment_id=command.payment_id,
                payment_request_id=command.payment_request_id,
                amount=Money(amount=Decimal(str(command.amount))),
            )
        except (InvalidPaymentAllocationError, InvalidStateTransitionError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class ApplyDiscountHandler(
    CommandHandler[ApplyDiscountCommand, Result[BillingAccountDTO, Failure]]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        discount_policy: DiscountPolicy | None = None,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._discount_policy = discount_policy or DiscountPolicy()
        self._current_user = current_user

    def handle(
        self, command: ApplyDiscountCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)

        if not self._discount_policy.validate_discount(
            value=command.discount_value,
            discount_type=command.discount_type,
        ):
            return Result.failure(
                Failure(
                    code="DISCOUNT_POLICY_VIOLATION",
                    message=f"Discount value {command.discount_value} for type {command.discount_type} violates policy",
                )
            )

        discount = FinancialDiscount(
            id=self._repository.next_id(),
            type=DiscountType(command.discount_type),
            value=command.discount_value,
            reason=command.reason,
            authorized_by=_actor(command.authorized_by, self._current_user),
        )

        try:
            account.apply_discount(
                payment_request_id=command.payment_request_id,
                discount=discount,
            )
        except (InvalidStateTransitionError, LedgerInvariantViolationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))

        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class IssueRefundHandler(
    CommandHandler[IssueRefundCommand, Result[BillingAccountDTO, Failure]]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._current_user = current_user

    def handle(
        self, command: IssueRefundCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        try:
            account.issue_refund(
                payment_request_id=command.payment_request_id,
                amount=Money(amount=Decimal(str(command.amount))),
                refund_type=RefundType(command.refund_type),
                reason=command.reason,
                authorized_by=_actor(command.authorized_by, self._current_user),
            )
        except (
            InvalidStateTransitionError,
            RefundLimitExceededError,
            LedgerInvariantViolationError,
            ValueError,
        ) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class TransferCreditHandler(
    CommandHandler[TransferCreditCommand, Result[BillingAccountDTO, Failure]]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._current_user = current_user

    def handle(
        self, command: TransferCreditCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        try:
            account.transfer_credit(
                target_billing_account_id=command.target_billing_account_id,
                amount=Money(amount=Decimal(str(command.amount))),
                authorized_by=_actor(command.authorized_by, self._current_user),
            )
        except (LedgerInvariantViolationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class MarkPaymentRequestOverdueHandler(
    CommandHandler[
        MarkPaymentRequestOverdueCommand, Result[BillingAccountDTO, Failure]
    ]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: MarkPaymentRequestOverdueCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        try:
            account.mark_payment_request_overdue(command.payment_request_id)
        except (InvalidStateTransitionError, OutstandingNegativeError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class CancelPaymentRequestHandler(
    CommandHandler[
        CancelPaymentRequestCommand, Result[BillingAccountDTO, Failure]
    ]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CancelPaymentRequestCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        try:
            account.cancel_payment_request(command.payment_request_id)
        except (InvalidStateTransitionError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class DeactivateBillingAccountHandler(
    CommandHandler[
        DeactivateBillingAccountCommand, Result[BillingAccountDTO, Failure]
    ]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: DeactivateBillingAccountCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        try:
            account.deactivate()
        except InvalidStateTransitionError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class ReactivateBillingAccountHandler(
    CommandHandler[
        ReactivateBillingAccountCommand, Result[BillingAccountDTO, Failure]
    ]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: ReactivateBillingAccountCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        try:
            account.reactivate()
        except InvalidStateTransitionError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


class CloseBillingAccountHandler(
    CommandHandler[CloseBillingAccountCommand, Result[BillingAccountDTO, Failure]]
):
    def __init__(
        self,
        repository: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CloseBillingAccountCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, command.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        try:
            account.close()
        except InvalidStateTransitionError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(account)
        self._uow.commit()
        self._event_publisher.publish_many(account.pull_events())
        return Result.success(_account_to_dto(account))


# --- CashSession Command Handlers ---


class OpenCashSessionHandler(
    CommandHandler[OpenCashSessionCommand, Result[CashSessionDTO, Failure]]
):
    def __init__(
        self,
        repository: CashSessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: OpenCashSessionCommand
    ) -> Result[CashSessionDTO, Failure]:
        active = self._repository.get_active_by_cashier(command.cashier_id)
        if active is not None:
            return Result.failure(
                Failure(
                    code="ACTIVE_SESSION_EXISTS",
                    message=f"Cashier {command.cashier_id} already has an active session",
                )
            )
        session = CashSession.open(
            cashier_id=command.cashier_id,
            opening_balance=Money(amount=Decimal(str(command.opening_balance))),
        )
        if command.session_id:
            object.__setattr__(session, "id", command.session_id)
        self._repository.add(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class RecordCashMovementHandler(
    CommandHandler[RecordCashMovementCommand, Result[CashSessionDTO, Failure]]
):
    def __init__(
        self,
        repository: CashSessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._current_user = current_user

    def handle(
        self, command: RecordCashMovementCommand
    ) -> Result[CashSessionDTO, Failure]:
        session, failure = _get_or_fail(self._repository, command.cash_session_id, "CashSession")
        if failure:
            return Result.failure(failure)
        try:
            session.record_movement(
                type=CashMovementType(command.movement_type),
                amount=Money(amount=Decimal(str(command.amount))),
                payment_id=command.payment_id,
                recorded_by=_actor(command.recorded_by, self._current_user),
                notes=command.notes,
            )
        except (CashSessionClosedError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class CloseCashSessionHandler(
    CommandHandler[CloseCashSessionCommand, Result[CashSessionDTO, Failure]]
):
    def __init__(
        self,
        repository: CashSessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        cash_session_policy: CashSessionPolicy | None = None,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._cs_policy = cash_session_policy or CashSessionPolicy()

    def handle(
        self, command: CloseCashSessionCommand
    ) -> Result[CashSessionDTO, Failure]:
        session, failure = _get_or_fail(self._repository, command.cash_session_id, "CashSession")
        if failure:
            return Result.failure(failure)
        try:
            session.close(
                closing_balance=Money(amount=Decimal(str(command.closing_balance))),
                variance_threshold=self._cs_policy.variance_threshold,
            )
        except InvalidStateTransitionError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class AuditCashSessionHandler(
    CommandHandler[AuditCashSessionCommand, Result[CashSessionDTO, Failure]]
):
    def __init__(
        self,
        repository: CashSessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._current_user = current_user

    def handle(
        self, command: AuditCashSessionCommand
    ) -> Result[CashSessionDTO, Failure]:
        session, failure = _get_or_fail(self._repository, command.cash_session_id, "CashSession")
        if failure:
            return Result.failure(failure)
        try:
            session.audit(audited_by=_actor(command.audited_by, self._current_user))
        except InvalidStateTransitionError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


class ReconcileCashSessionHandler(
    CommandHandler[ReconcileCashSessionCommand, Result[CashSessionDTO, Failure]]
):
    def __init__(
        self,
        repository: CashSessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._current_user = current_user

    def handle(
        self, command: ReconcileCashSessionCommand
    ) -> Result[CashSessionDTO, Failure]:
        session, failure = _get_or_fail(self._repository, command.cash_session_id, "CashSession")
        if failure:
            return Result.failure(failure)
        try:
            session.reconcile(reconciled_by=_actor(command.reconciled_by, self._current_user))
        except InvalidStateTransitionError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._uow.commit()
        self._event_publisher.publish_many(session.pull_events())
        return Result.success(_session_to_dto(session))


# --- Query Handlers ---


class GetBillingAccountByIdHandler(
    QueryHandler[
        GetBillingAccountByIdQuery, Result[BillingAccountDTO, Failure]
    ]
):
    def __init__(self, repository: BillingAccountRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetBillingAccountByIdQuery
    ) -> Result[BillingAccountDTO, Failure]:
        account, failure = _get_or_fail(self._repository, query.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        return Result.success(_account_to_dto(account))


class GetBillingAccountByStudentHandler(
    QueryHandler[
        GetBillingAccountByStudentQuery, Result[BillingAccountDTO, Failure]
    ]
):
    def __init__(self, repository: BillingAccountRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetBillingAccountByStudentQuery
    ) -> Result[BillingAccountDTO, Failure]:
        account = self._repository.get_by_student(query.student_id)
        if account is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"BillingAccount for student {query.student_id} not found",
                )
            )
        return Result.success(_account_to_dto(account))


class GetCashSessionByIdHandler(
    QueryHandler[GetCashSessionByIdQuery, Result[CashSessionDTO, Failure]]
):
    def __init__(self, repository: CashSessionRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetCashSessionByIdQuery
    ) -> Result[CashSessionDTO, Failure]:
        session, failure = _get_or_fail(self._repository, query.cash_session_id, "CashSession")
        if failure:
            return Result.failure(failure)
        return Result.success(_session_to_dto(session))


class GetActiveCashSessionByCashierHandler(
    QueryHandler[
        GetActiveCashSessionByCashierQuery, Result[CashSessionDTO | None, Failure]
    ]
):
    def __init__(self, repository: CashSessionRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetActiveCashSessionByCashierQuery
    ) -> Result[CashSessionDTO | None, Failure]:
        session = self._repository.get_active_by_cashier(query.cashier_id)
        if session is None:
            return Result.success(None)
        return Result.success(_session_to_dto(session))


class GetPaymentRequestHandler(
    QueryHandler[
        GetPaymentRequestQuery, Result[PaymentRequestDTO, Failure]
    ]
):
    def __init__(self, repository: BillingAccountRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetPaymentRequestQuery
    ) -> Result[PaymentRequestDTO, Failure]:
        account, failure = _get_or_fail(self._repository, query.billing_account_id, "BillingAccount")
        if failure:
            return Result.failure(failure)
        pr = account.payment_requests.get(query.payment_request_id)
        if pr is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"PaymentRequest {query.payment_request_id} not found on account {query.billing_account_id}",
                )
            )
        return Result.success(_to_payment_request_dto(pr))
