from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.domains.finance.events.contract_cancelled import ContractCancelled
from app.domains.finance.events.contract_created import ContractCreated
from app.domains.finance.exceptions import (
    InvalidFinanceResultError,
    InvalidFinanceStateError,
)
from app.domains.finance.identifiers import FinancialContractId
from app.domains.finance.value_objects.contract_status import ContractStatus
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class FinancialContract(AggregateRoot[FinancialContractId]):
    """Production-aligned FinancialContract aggregate (ADR-035 §4) — 1:1
    with the live ``financial_contracts`` table.

    Tenant-by-construction: ``tenant_id`` on every row. ``enrollment_id``
    is the reference-only FK identity anchor to Enrollment (ADR-035 §6 —
    Finance never writes enrollments; same-tenant probe -> 404 at the
    application layer). ``currency`` defaults to DZD (legacy schema
    default). Amounts are ``numeric`` (12,2) parity — computed total =
    base_amount - discount_amount + registration_fee (legacy production
    formula, preserved verbatim).

    Lifecycle (ADR-035 §5): created ACTIVE (legacy
    ``BillingService.create_contract`` truth); ACTIVE -> CANCELLED
    (CancelContract — guarded: no invoice of the contract may carry
    recorded payments). DRAFT/COMPLETED stay ratified states with no
    command edge in the v1 surface.
    """

    tenant_id: str
    enrollment_id: str
    currency: str
    base_amount: Decimal
    discount_amount: Decimal
    registration_fee: Decimal
    status: ContractStatus = ContractStatus.ACTIVE
    created_at: datetime | None = None
    # ADR-048 (GC-1 = B) — the explicit monthly fee. ``None`` on every
    # legacy contract: those keep the one-shot behaviour and are never
    # billed monthly (Q8 — no retroactive billing). ``base_amount`` keeps
    # its legacy meaning (Q7 — the contract total, unchanged).
    monthly_amount: Decimal | None = None
    # P2 (GC-8, bounded) — every applied discount records who authorised it
    # and why. Legacy rows keep NULL: no actor is invented for history.
    discount_reason: str | None = None
    discount_actor_id: str | None = None
    # S4 (F-DP-03) — the book-package fee captured at contracting time.
    # ``None`` on contracts whose enrollment group assigns no priced
    # package (and on every legacy row). The captured version id is the
    # provenance of the amount; the first invoice carries the BOOKS line.
    book_fee: Decimal | None = None
    book_package_version_id: str | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        enrollment_id: str,
        currency: str,
        base_amount: Decimal,
        discount_amount: Decimal,
        registration_fee: Decimal,
        contract_id: FinancialContractId | None = None,
        monthly_amount: Decimal | None = None,
        discount_reason: str | None = None,
        discount_actor_id: str | None = None,
        book_fee: Decimal | None = None,
        book_package_version_id: str | None = None,
    ) -> "FinancialContract":
        """Create a contract (CreateContract) — lands ACTIVE (legacy
        production truth). The contract total must be >= 0 (legacy
        ``PaymentAmountException`` parity -> InvalidFinanceResultError ->
        VALIDATION 400). A non-zero discount must carry a reason (P2 /
        BR-FIN-032)."""

        fee = book_fee if book_fee is not None else Decimal("0")
        if fee < 0:
            raise InvalidFinanceResultError(
                "book fee cannot be negative"
            )
        if fee > 0 and not book_package_version_id:
            raise InvalidFinanceResultError(
                "a book fee requires its package version provenance"
            )
        if book_fee is None and book_package_version_id is not None:
            raise InvalidFinanceResultError(
                "a package version cannot be captured without a book fee"
            )
        total = base_amount - discount_amount + registration_fee + fee
        if total < 0:
            raise InvalidFinanceResultError(
                "contract total (base - discount + fee) cannot be negative"
            )
        reason = (discount_reason or "").strip() or None
        if discount_amount > 0 and reason is None:
            raise InvalidFinanceResultError(
                "discount reason is required when a discount is applied"
            )
        final_id = contract_id or FinancialContractId(str(uuid.uuid4()))
        contract = FinancialContract(
            id=final_id,
            tenant_id=tenant_id,
            enrollment_id=enrollment_id,
            currency=currency,
            base_amount=base_amount,
            discount_amount=discount_amount,
            registration_fee=registration_fee,
            status=ContractStatus.ACTIVE,
            created_at=datetime.now(UTC),
            monthly_amount=monthly_amount,
            discount_reason=reason,
            discount_actor_id=discount_actor_id,
            book_fee=book_fee,
            book_package_version_id=book_package_version_id,
        )
        contract.record_event(
            ContractCreated(
                aggregate_id=str(contract.id),
                aggregate_type="FinancialContract",
                contract_id=str(contract.id),
                tenant_id=tenant_id,
                enrollment_id=enrollment_id,
                currency=currency,
                base_amount=base_amount,
                discount_amount=discount_amount,
                registration_fee=registration_fee,
                status=contract.status.value,
                book_fee=book_fee,
                book_package_version_id=book_package_version_id,
            )
        )
        return contract

    def cancel(self) -> None:
        """ACTIVE -> CANCELLED — TERMINAL (CancelContract).

        The payment guard lives at the application layer (COUNT probe over
        the contract's invoices -> ConflictError -> 409 — ADR-035 §5/§9).
        No transition leaves CANCELLED."""

        self._transition(
            target=ContractStatus.CANCELLED,
            event_factory=lambda: ContractCancelled(
                aggregate_id=str(self.id),
                aggregate_type="FinancialContract",
                contract_id=str(self.id),
                tenant_id=self.tenant_id,
                enrollment_id=self.enrollment_id,
                status=self.status.value,
            ),
        )

    # ------------------------------------------------------------------
    # Internals.
    # ------------------------------------------------------------------

    def _transition(
        self,
        target: ContractStatus,
        event_factory: object,  # Callable[[], DomainEvent]
    ) -> None:
        if not self.status.can_transition_to(target):
            raise InvalidFinanceStateError(
                f"Cannot transition from {self.status.value} to {target.value}"
            )
        self.status = target
        self._increment_version()
        self.record_event(event_factory())  # type: ignore[operator]