from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from app.domains.finance.entities.cash_movement import CashMovement
from app.domains.finance.events.cash_movement_recorded import CashMovementRecorded
from app.domains.finance.events.cash_session_audited import CashSessionAudited
from app.domains.finance.events.cash_session_closed import CashSessionClosed
from app.domains.finance.events.cash_session_opened import CashSessionOpened
from app.domains.finance.events.cash_session_reconciled import CashSessionReconciled
from app.domains.finance.events.cash_variance_exceeded import CashVarianceExceeded
from app.domains.finance.exceptions.finance_exceptions import (
    CashSessionClosedError,
    InvalidStateTransitionError,
)
from app.domains.finance.value_objects.cash_movement_type import CashMovementType
from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.session_status import SessionStatus
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.concurrency_token import ConcurrencyToken


@dataclass(kw_only=True)
class CashSession(AggregateRoot[str]):
    """Aggregate root representing a cashier shift.
    Owns CashMovements with opening/closing balance and variance tracking.
    BR-FIN-025 to BR-FIN-029, INV-FIN-019 to INV-FIN-027.
    """

    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    cashier_id: str
    status: str = SessionStatus.OPEN
    opening_balance: Money = field(default_factory=Money.zero)
    closing_balance: Money | None = None
    opened_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    closed_at: datetime | None = None
    movements: list[CashMovement] = field(default_factory=list)

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def open(cashier_id: str, opening_balance: Money | None = None) -> CashSession:
        session = CashSession(
            id=str(uuid.uuid4()),
            cashier_id=cashier_id,
            opening_balance=opening_balance or Money(amount=Decimal(0)),
        )
        session.record_event(
            CashSessionOpened(
                aggregate_id=session.id,
                aggregate_type="CashSession",
                session_id=session.id,
                cashier_id=cashier_id,
                opening_balance=session.opening_balance,
                opened_at=session.opened_at,
            )
        )
        return session

    def record_movement(
        self,
        type: CashMovementType,
        amount: Money,
        payment_id: str | None = None,
        recorded_by: str = "",
        notes: str | None = None,
    ) -> str:
        if self.status not in (SessionStatus.OPEN, SessionStatus.RECEIVING_PAYMENTS):
            raise CashSessionClosedError(self.id)
        if type == CashMovementType.PAYMENT_RECEIVED and not payment_id:
            raise ValueError("PAYMENT_RECEIVED movement requires payment_id")
        movement_id = str(uuid.uuid4())
        movement = CashMovement(
            id=movement_id,
            type=type,
            amount=amount,
            payment_id=payment_id,
            recorded_by=recorded_by,
            notes=notes,
        )
        self.movements.append(movement)
        if self.status == SessionStatus.OPEN:
            self.status = SessionStatus.RECEIVING_PAYMENTS
        self._increment_version()
        self.record_event(
            CashMovementRecorded(
                aggregate_id=self.id,
                aggregate_type="CashSession",
                movement_id=movement_id,
                session_id=self.id,
                type=type.value,
                amount=amount,
                payment_id=payment_id,
                recorded_at=movement.recorded_at,
                recorded_by=recorded_by,
            )
        )
        return movement_id

    def close(self, closing_balance: Money, variance_threshold: float | None = None) -> None:
        if self.status not in (SessionStatus.OPEN, SessionStatus.RECEIVING_PAYMENTS):
            raise InvalidStateTransitionError("CashSession", self.status, SessionStatus.CLOSED)
        self.closing_balance = closing_balance
        self.closed_at = datetime.now(timezone.utc)
        variance = self.calculate_variance()
        self.status = SessionStatus.CLOSED
        self._increment_version()
        self.record_event(
            CashSessionClosed(
                aggregate_id=self.id,
                aggregate_type="CashSession",
                session_id=self.id,
                closing_balance=closing_balance,
                expected_balance=self.expected_balance(),
                variance=variance,
                closed_at=self.closed_at,
            )
        )
        if variance_threshold is not None and abs(variance.amount) > Decimal(str(variance_threshold)):
            expected = self.expected_balance()
            self.record_event(
                CashVarianceExceeded(
                    aggregate_id=self.id,
                    aggregate_type="CashSession",
                    session_id=self.id,
                    cashier_id=self.cashier_id,
                    expected_amount=expected,
                    actual_amount=closing_balance,
                    variance=variance,
                    threshold=variance_threshold,
                    closed_at=self.closed_at,
                )
            )

    def audit(self, audited_by: str) -> None:
        if self.status != SessionStatus.CLOSED:
            raise InvalidStateTransitionError("CashSession", self.status, SessionStatus.AUDITED)
        self.status = SessionStatus.AUDITED
        self._increment_version()
        self.record_event(
            CashSessionAudited(
                aggregate_id=self.id,
                aggregate_type="CashSession",
                session_id=self.id,
                audited_by=audited_by,
                audited_at=datetime.now(timezone.utc),
            )
        )

    def reconcile(self, reconciled_by: str) -> None:
        if self.status not in (SessionStatus.AUDITED, SessionStatus.NEEDS_INVESTIGATION):
            raise InvalidStateTransitionError("CashSession", self.status, SessionStatus.RECONCILED)
        self.status = SessionStatus.RECONCILED
        self._increment_version()
        self.record_event(
            CashSessionReconciled(
                aggregate_id=self.id,
                aggregate_type="CashSession",
                session_id=self.id,
                reconciled_by=reconciled_by,
                reconciled_at=datetime.now(timezone.utc),
                final_variance=self.calculate_variance(),
            )
        )

    def expected_balance(self) -> Money:
        total = self.opening_balance.amount
        for m in self.movements:
            if m.type == CashMovementType.PAYMENT_RECEIVED:
                total += m.amount.amount
            elif m.type == CashMovementType.DISBURSEMENT:
                total -= m.amount.amount
            elif m.type == CashMovementType.ADJUSTMENT:
                total += m.amount.amount
        return Money(amount=total)

    def calculate_variance(self) -> Money:
        if self.closing_balance is None:
            return Money(amount=Decimal(0))
        expected = self.expected_balance().amount
        closing = self.closing_balance.amount
        return Money(amount=expected - closing)
