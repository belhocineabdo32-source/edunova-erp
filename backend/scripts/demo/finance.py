"""ACT-16 demo finance (§3 — "contracts, invoices, payments, refund records
ONLY if the existing verified finance surface supports a safe demo record").

The shipped surface (ADR-035, BCMP-008; refunds ADR-040, BCMP-014):

  * ``CreateContract`` creates the FinancialContract ACTIVE **and** issues
    its invoice in one command — ``total = base - discount + fee``, invoice
    ``PENDING``, number ``INV-{contract_id[:8]}``. The seed never inserts an
    invoice itself; there is no command that does.
  * ``RecordPayment`` applies money to an invoice. Overpayment is refused;
    ``balance == 0`` settles it to ``PAID`` (``InvoiceSettled``).
  * ``CreateRefund`` records the money-out fact against an invoice, capped
    at ``SUM(payments) - SUM(prior refunds)`` (RT-1), reason required
    (RT-3), recording only — EduNova never moves money (RT-4).

**Why a refund is seeded at all.** §3 allows one only if the verified
surface supports a safe demo record, and this one does: it is invoice-scoped,
it is capped by what was actually paid, it is immutable (no update/delete
route exists), and it carries a first-class ``idempotency_key`` whose replay
returns the existing row. That last property is the shipped surface handing
the seed its own idempotency, which is exactly what §7 asks for.

**No pricing rule is invented (§4).** ``discount_amount`` is 0.00 on every
contract. The field is shipped and the command accepts it, but any nonzero
value in a demo answers a question no ratification asks — why this family,
why this amount — and §4 forbids inventing sibling discounts, family billing
or pricing rules. One price, three enrollments, three different payment
positions: that is the realistic part, and it needs no rule.

**Nothing else from the rejected vocabulary (ADR-035 §3/§11, §4).** No
billing account, no cash session, no ledger entry, no payment request, no
credit transfer, no cadence, no instalment plan. A partial payment here is
one payment that happens to be smaller than the balance — not a schedule.

**No contract is cancelled.** ``CancelContract`` is shipped and its refund
coverage guard is certified, but exercising it would put the money-out side
of cancellation into the demo, and §8 asks for a compact scenario, not a
tour of the terminal states.

**Idempotency (§7)** per row: ``find_by_enrollment`` for the contract (the
handler's own CONFLICT guard, read before it fires), the deterministic
payment ``reference`` for a payment, and the ``idempotency_key`` replay for
the refund. The invoice needs no probe — it exists iff the contract does.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.finance.commands import (
    CreateContractCommand,
    CreateRefundCommand,
    RecordPaymentCommand,
)
from app.application.finance.handlers import (
    CreateContractHandler,
    CreateRefundHandler,
    RecordPaymentHandler,
    _FinanceReferenceValidator,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.finance.financial_contract_repository import (
    SqlAlchemyFinancialContractRepository,
)
from app.infrastructure.persistence.finance.invoice_repository import (
    SqlAlchemyInvoiceRepository,
)
from app.infrastructure.persistence.finance.payment_repository import (
    SqlAlchemyPaymentRepository,
)
from app.infrastructure.persistence.finance.refund_repository import (
    SqlAlchemyRefundRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.enrollment_repository import EnrollmentRepository
from scripts.demo.context import DemoContext, SeedFailure, run
from scripts.demo.enrollment import EnrollmentSet

# One price for the placement track. Total per contract = 20000.00 DZD.
CURRENCY = "DZD"
BASE_AMOUNT = Decimal("18000.00")
DISCOUNT_AMOUNT = Decimal("0.00")  # see the module docstring — §4.
REGISTRATION_FEE = Decimal("2000.00")
CONTRACT_TOTAL = BASE_AMOUNT - DISCOUNT_AMOUNT + REGISTRATION_FEE
DUE_DATE = date(2026, 9, 30)

# Three payment positions: settled, part-paid, untouched.
FULL_PAYMENT = CONTRACT_TOTAL
FULL_PAYMENT_METHOD = "CASH"
FULL_PAYMENT_REFERENCE = "DEMO-PAY-SETTLED"

PARTIAL_PAYMENT = Decimal("8000.00")
PARTIAL_PAYMENT_METHOD = "BANK_TRANSFER"
PARTIAL_PAYMENT_REFERENCE = "DEMO-PAY-PARTIAL"

# The refund fact, against the settled invoice only (RT-1 caps it at what
# was actually paid). The reason states what happened; it does not state a
# policy, because the demo has no refund policy to state.
REFUND_AMOUNT = Decimal("2000.00")
REFUND_REASON = (
    "Recorded at the family's request — the office returned part of the "
    "settled invoice in cash."
)
REFUND_RETURN_METHOD = "CASH"
REFUND_IDEMPOTENCY_KEY = "ACT16-DEMO-REFUND-SETTLED-1"


@dataclass(frozen=True)
class FinanceSet:
    """What the finance step produced."""

    contract_ids: tuple[str, ...]
    invoice_ids: tuple[str, ...]
    payment_ids: tuple[str, ...]
    refund_id: str


# ---------------------------------------------------------------------------
# Collaborators — the wiring app/api/v1/finance.py uses
# ---------------------------------------------------------------------------


def _contracts(ctx: DemoContext) -> SqlAlchemyFinancialContractRepository:
    return SqlAlchemyFinancialContractRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _invoices(ctx: DemoContext) -> SqlAlchemyInvoiceRepository:
    return SqlAlchemyInvoiceRepository(ctx.session, tenant_id=ctx.tenant_id)


def _payments(ctx: DemoContext) -> SqlAlchemyPaymentRepository:
    return SqlAlchemyPaymentRepository(ctx.session, tenant_id=ctx.tenant_id)


def _refunds(ctx: DemoContext) -> SqlAlchemyRefundRepository:
    return SqlAlchemyRefundRepository(ctx.session, tenant_id=ctx.tenant_id)


def _validator(ctx: DemoContext) -> _FinanceReferenceValidator:
    """Enrollment reference only — ADR-035 §6. Finance never writes an
    enrollment and no price gateway is ratified, so nothing else is wired."""
    return _FinanceReferenceValidator(EnrollmentRepository(ctx.session))


# ---------------------------------------------------------------------------
# Contract + invoice (one command, ADR-035 §5)
# ---------------------------------------------------------------------------


def contract_for(ctx: DemoContext, enrollment_id: str) -> str | None:
    """The handler's own CONFLICT guard, read before it can fire (§7)."""
    existing = _contracts(ctx).find_by_enrollment(ctx.tenant_id, enrollment_id)
    return None if existing is None else str(existing.id)


def invoice_of(ctx: DemoContext, contract_id: str) -> str:
    """The single invoice ``CreateContract`` issued for this contract."""
    invoices = _invoices(ctx).list_by_contract(ctx.tenant_id, contract_id)
    if not invoices:
        raise SeedFailure(f"Contract {contract_id} has no invoice")
    return str(invoices[0].id)


def create_contract(ctx: DemoContext, enrollment_id: str) -> str:
    """Contract ACTIVE + invoice PENDING. Returns the contract id."""
    existing = contract_for(ctx, enrollment_id)
    if existing is not None:
        return existing
    dto = run(
        CreateContractHandler(
            _contracts(ctx),
            _invoices(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            DomainEventDispatcher(),
            _validator(ctx),
        ),
        CreateContractCommand(
            tenant_id=ctx.tenant_id,
            enrollment_id=enrollment_id,
            currency=CURRENCY,
            base_amount=BASE_AMOUNT,
            discount_amount=DISCOUNT_AMOUNT,
            registration_fee=REGISTRATION_FEE,
            due_date=DUE_DATE,
        ),
        f"Financial contract for enrollment {enrollment_id}",
    )
    return dto.id


# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------


def record_payment(
    ctx: DemoContext,
    invoice_id: str,
    *,
    amount: Decimal,
    method: str,
    reference: str,
) -> str:
    """One payment against one invoice. Returns the id, existing or new.

    The probe is the payment's own ``reference`` — a value the seed chose
    and can recognise. The table does not constrain it and the seed does not
    ask it to (§7); a real school records two cash payments with the same
    blank reference all the time, and that must keep working.
    """
    for payment in _payments(ctx).list_by_invoice(ctx.tenant_id, invoice_id):
        if payment.reference == reference:
            return str(payment.id)
    dto = run(
        RecordPaymentHandler(
            _invoices(ctx),
            _payments(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            DomainEventDispatcher(),
            _contracts(ctx),
        ),
        RecordPaymentCommand(
            tenant_id=ctx.tenant_id,
            invoice_id=invoice_id,
            amount=amount,
            method=method,
            reference=reference,
        ),
        f"{method} payment of {amount} on invoice {invoice_id}",
    )
    return dto.id


# ---------------------------------------------------------------------------
# Refund — the money-out fact (ADR-040, recording only)
# ---------------------------------------------------------------------------


def record_refund(
    ctx: DemoContext,
    invoice_id: str,
    *,
    amount: Decimal,
    reason: str,
    idempotency_key: str,
    return_method: str | None = None,
) -> str:
    """One refund record. Returns the id, existing or new.

    No probe is written here: the handler's first act is an
    ``idempotency_key`` lookup that returns the existing record with
    ``replayed=True``. That is the shipped surface being idempotent, and the
    seed leans on it rather than adding a rule of its own (§7).
    """
    result = run(
        CreateRefundHandler(
            _contracts(ctx),
            _invoices(ctx),
            _payments(ctx),
            _refunds(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            DomainEventDispatcher(),
        ),
        CreateRefundCommand(
            tenant_id=ctx.tenant_id,
            invoice_id=invoice_id,
            amount=amount,
            reason=reason,
            idempotency_key=idempotency_key,
            return_method=return_method,
        ),
        f"Refund of {amount} on invoice {invoice_id}",
    )
    return result.dto.id


# ---------------------------------------------------------------------------
# The step
# ---------------------------------------------------------------------------


def seed_finance(ctx: DemoContext, enrollments: EnrollmentSet) -> FinanceSet:
    """One contract per enrollment, three payment positions, one refund.

    Position by cohort order, so a re-run lands the same story on the same
    enrollment:

      1. the admission handoff's enrollment — paid in full, invoice PAID,
         and the one refund recorded against it;
      2. the first direct enrollment — one bank transfer, invoice
         PARTIALLY_PAID;
      3. the second — invoice PENDING, nothing paid.

    A cohort of any other size still works: position 3 is the default, so
    extra enrollments simply get an unpaid invoice.
    """
    contract_ids: list[str] = []
    invoice_ids: list[str] = []
    payment_ids: list[str] = []
    refund_id = ""

    for index, enrollment_id in enumerate(enrollments.all_ids):
        contract_id = create_contract(ctx, enrollment_id)
        invoice_id = invoice_of(ctx, contract_id)
        contract_ids.append(contract_id)
        invoice_ids.append(invoice_id)

        if index == 0:
            payment_ids.append(
                record_payment(
                    ctx,
                    invoice_id,
                    amount=FULL_PAYMENT,
                    method=FULL_PAYMENT_METHOD,
                    reference=FULL_PAYMENT_REFERENCE,
                )
            )
            refund_id = record_refund(
                ctx,
                invoice_id,
                amount=REFUND_AMOUNT,
                reason=REFUND_REASON,
                idempotency_key=REFUND_IDEMPOTENCY_KEY,
                return_method=REFUND_RETURN_METHOD,
            )
        elif index == 1:
            payment_ids.append(
                record_payment(
                    ctx,
                    invoice_id,
                    amount=PARTIAL_PAYMENT,
                    method=PARTIAL_PAYMENT_METHOD,
                    reference=PARTIAL_PAYMENT_REFERENCE,
                )
            )

    if not refund_id:
        raise SeedFailure("The demo cohort produced no settled invoice")

    return FinanceSet(
        contract_ids=tuple(contract_ids),
        invoice_ids=tuple(invoice_ids),
        payment_ids=tuple(payment_ids),
        refund_id=refund_id,
    )
