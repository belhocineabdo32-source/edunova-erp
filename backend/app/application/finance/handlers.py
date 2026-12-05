from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.application.command import CommandHandler
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.event_publisher import EventPublisher
from app.application.finance.billing_period import (
    clamp_money,
    month_bounds,
    period_bounds,
    prorated_amount,
)
from app.application.finance.commands import (
    AddBillingAccountMemberCommand,
    AllocatePaymentCommand,
    CancelContractCommand,
    CloseBillingAccountCommand,
    CreateBillingAccountCommand,
    CreateContractCommand,
    CreateRefundCommand,
    IssuePeriodInvoicesCommand,
    RecordAccountPaymentCommand,
    RecordBookSaleCommand,
    RecordPaymentCommand,
    RemoveBillingAccountMemberCommand,
    ReverseAllocationCommand,
)
from app.application.finance.dtos import (
    AllocationProposalDTO,
    AllocationProposalLineDTO,
    BillingAccountDTO,
    BillingPeriodPreviewDTO,
    BillingPeriodSummaryDTO,
    BookSaleDTO,
    BookSaleItemDTO,
    ContractDTO,
    CreateRefundResult,
    InvoiceDTO,
    InvoiceLineDTO,
    PaymentAllocationDTO,
    PaymentDTO,
    RefundDTO,
    StudentAccountDTO,
)
from app.application.finance.queries import (
    GetAllocationProposalQuery,
    GetBillingAccountByIdQuery,
    GetBookSaleByIdQuery,
    GetContractByEnrollmentQuery,
    GetContractByIdQuery,
    GetInvoiceByIdQuery,
    GetRefundByIdQuery,
    ListAllocationsByAccountQuery,
    ListBillingAccountsQuery,
    ListBookSalesQuery,
    ListContractsQuery,
    ListInvoicesByContractQuery,
    ListInvoicesQuery,
    ListPaymentsByInvoiceQuery,
    ListRefundsByContractQuery,
    ListRefundsByInvoiceQuery,
    ListStudentAccountsQuery,
)
from app.application.finance.read_models import (
    AllocationProposalReadModel,
    BookSaleCatalogReadModel,
    GroupPackagePriceReadModel,
    StudentAccountReadModel,
    StudentReferenceProbe,
)
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.finance.entities.billing_account import BillingAccount
from app.domains.finance.entities.book_sale import BookSale, BookSaleItem
from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.entities.invoice_line import InvoiceLineItem
from app.domains.finance.entities.payment import Payment
from app.domains.finance.entities.payment_allocation import PaymentAllocation
from app.domains.finance.entities.refund import Refund
from app.domains.finance.exceptions import (
    InvalidFinanceResultError,
    InvalidFinanceStateError,
)
from app.domains.finance.identifiers import (
    BillingAccountId,
    BookSaleId,
    FinancialContractId,
    InvoiceId,
    PaymentAllocationId,
    RefundId,
)
from app.domains.finance.repositories import (
    BillingAccountRepository,
    BookSaleRepository,
    FinancialContractRepository,
    InvoiceRepository,
    PaymentAllocationRepository,
    PaymentRepository,
    RefundRepository,
)
from app.domains.finance.value_objects.billing_account_status import (
    BillingAccountStatus,
)
from app.domains.finance.value_objects.contract_status import ContractStatus
from app.domains.finance.value_objects.invoice_line_type import InvoiceLineType
from app.domains.finance.value_objects.invoice_status import InvoiceStatus
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.shared.result import Failure, Result
from app.models.enrollment import EnrollmentStatus
from app.repositories.enrollment_repository import EnrollmentRepository

# Legacy ORM repository used READ-ONLY for the cross-BC reference probe
# (ADR-035 §6 — frozen reader; single-writer discipline retained:
# finance writes only its own 3 tables; Enrollment owns enrollments).


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidFinanceStateError):
        # ADR-035 §5 — lifecycle violations are state conflicts: 409
        # (BCMP-007A F-1 precedent: the lifecycle-409 contract).
        return Failure(code="CONFLICT", message=str(e))
    if isinstance(e, InvalidFinanceResultError):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _is_active_enrollment(status: object) -> bool:
    """``Q4`` bills only an enrollment that is ACTIVE at issuance.

    ``EnrollmentStatus`` is a ``str`` enum, so this holds for both the
    enum member and the persisted value ``"active"``.
    """
    return status == EnrollmentStatus.ACTIVE


def _payment_dto(payment: Payment) -> PaymentDTO:
    return PaymentDTO(
        id=str(payment.id),
        tenant_id=payment.tenant_id,
        amount=payment.amount,
        method=payment.method,
        invoice_id=payment.invoice_id,
        billing_account_id=payment.billing_account_id,
        reference=payment.reference,
        paid_at=payment.paid_at,
    )


def _refund_dto(refund: Refund) -> RefundDTO:
    return RefundDTO(
        id=str(refund.id),
        tenant_id=refund.tenant_id,
        contract_id=refund.contract_id,
        invoice_id=refund.invoice_id,
        payment_id=refund.payment_id,
        amount=refund.amount,
        reason=refund.reason,
        reason_code=refund.reason_code,
        created_by=refund.created_by,
        status=refund.status,
        return_method=refund.return_method,
        external_reference=refund.external_reference,
        created_at=refund.created_at,
    )


def _invoice_line_items(
    *, amount: Decimal, registration_fee: Decimal,
    book_fee: Decimal | None = None,
) -> tuple[InvoiceLineItem, ...]:
    """P2 — split an invoice amount into non-negative components.

    The one-time book-package fee (S4) is charged first and exactly, then
    the registration fee is charged, capped at what remains so a contract
    whose discount wipes the rest still sums exactly (the ``Q9`` clamp can
    leave less than the fees). Everything left is the tuition component;
    the discount has already reduced it. The invariant
    ``SUM(lines.amount) == invoice.amount`` therefore holds by
    construction for every creation path (legacy, first period, period
    issuance).
    """
    total = amount if amount > 0 else Decimal("0")
    books = book_fee if book_fee is not None and book_fee > 0 else Decimal("0")
    if books > total:
        books = total
    registration = (
        registration_fee if registration_fee > 0 else Decimal("0")
    )
    if registration > total - books:
        registration = total - books
    tuition = total - books - registration
    items: list[InvoiceLineItem] = []
    if tuition > 0:
        items.append(
            InvoiceLineItem(
                line_type=InvoiceLineType.TUITION, amount=tuition
            )
        )
    if registration > 0:
        items.append(
            InvoiceLineItem(
                line_type=InvoiceLineType.REGISTRATION,
                amount=registration,
            )
        )
    if books > 0:
        items.append(
            InvoiceLineItem(
                line_type=InvoiceLineType.BOOKS,
                amount=books,
                description="Book package",
            )
        )
    return tuple(items)


def _invoice_line_dto(line) -> InvoiceLineDTO:
    return InvoiceLineDTO(
        id=line.id,
        tenant_id=line.tenant_id,
        invoice_id=line.invoice_id,
        line_type=line.line_type,
        amount=line.amount,
        description=line.description,
        created_at=line.created_at,
    )


def _invoice_dto(
    invoice: Invoice, payments: tuple[PaymentDTO, ...] = ()
) -> InvoiceDTO:
    return InvoiceDTO(
        id=str(invoice.id),
        tenant_id=invoice.tenant_id,
        contract_id=invoice.contract_id,
        number=invoice.number,
        due_date=invoice.due_date,
        amount=invoice.amount,
        balance=invoice.balance,
        status=invoice.status,
        created_at=invoice.created_at,
        version=invoice.version,
        payments=payments,
        period_start=invoice.period_start,
        period_end=invoice.period_end,
        lines=tuple(_invoice_line_dto(line) for line in invoice.lines),
    )


def _contract_dto(
    contract: FinancialContract, invoices: tuple[InvoiceDTO, ...] = ()
) -> ContractDTO:
    return ContractDTO(
        id=str(contract.id),
        tenant_id=contract.tenant_id,
        enrollment_id=contract.enrollment_id,
        currency=contract.currency,
        base_amount=contract.base_amount,
        discount_amount=contract.discount_amount,
        registration_fee=contract.registration_fee,
        status=contract.status,
        created_at=contract.created_at,
        version=contract.version,
        invoices=invoices,
        monthly_amount=contract.monthly_amount,
        discount_reason=contract.discount_reason,
        discount_actor_id=contract.discount_actor_id,
        book_fee=contract.book_fee,
        book_package_version_id=contract.book_package_version_id,
    )


def _contract_with_invoices(
    contract: FinancialContract,
    invoices: InvoiceRepository,
    payments: PaymentRepository,
) -> ContractDTO:
    invoice_rows = invoices.list_by_contract(
        contract.tenant_id, str(contract.id)
    )
    return _contract_dto(
        contract,
        invoices=tuple(
            _invoice_dto(
                i,
                payments=tuple(
                    _payment_dto(p)
                    for p in payments.list_by_invoice(
                        i.tenant_id, str(i.id)
                    )
                ),
            )
            for i in invoice_rows
        ),
    )


def _first_period_invoice(
    contract: FinancialContract,
    command: CreateContractCommand,
    book_fee: Decimal,
) -> Invoice:
    """ADR-048 — the pro-rated first period plus the one-time fees.

    ``Q6``/`Q9`: the registration fee and the book-package fee (S4) are
    charged once, the discount is pro-rated with the net. The creation
    month is billed here exactly once; ``IssuePeriodInvoices`` later finds
    the row by ``(contract_id, period_start)`` and skips it.
    """
    activation = (
        contract.created_at.date()
        if contract.created_at is not None
        else datetime.now(UTC).date()
    )
    period_start, period_end = month_bounds(activation)
    net = (command.monthly_amount or Decimal("0")) - command.discount_amount
    prorated = prorated_amount(net, period_start, period_end, activation)
    amount = clamp_money(
        (prorated or Decimal("0"))
        + command.registration_fee
        + (book_fee if book_fee > 0 else Decimal("0"))
    )
    return Invoice.create(
        tenant_id=command.tenant_id,
        contract_id=str(contract.id),
        number=f"INV-{str(contract.id)[:8].upper()}-{period_start:%Y%m}",
        due_date=command.due_date,
        amount=amount,
        period_start=period_start,
        period_end=period_end,
        line_items=_invoice_line_items(
            amount=amount,
            registration_fee=command.registration_fee,
            book_fee=book_fee,
        ),
    )


class _FinanceReferenceValidator:
    """ADR-035 §6 invariant (read-only, BCMP-004/005/006/007
    ``_ReferenceValidator`` precedent — parity 404):

    ``enrollment_id`` references an existing same-tenant enrollment -> 404.
    Finance never writes enrollments (reference-only, identity-only —
    ADR-035 §6). No Group/Teaching/Admission coupling is ratified (no
    price gateways — the island's GroupPriceGateway is rejected).
    """

    def __init__(self, enrollments: EnrollmentRepository) -> None:
        self._enrollments = enrollments

    def validate(
        self, tenant_id: str, enrollment_id: str
    ) -> Failure | None:
        enrollment = self._enrollments.get_by_id(enrollment_id)
        if enrollment is None or enrollment.school_id != tenant_id:
            return _not_found("Enrollment", enrollment_id)
        return None


class CreateContractHandler(
    CommandHandler[CreateContractCommand, Result[ContractDTO, Failure]]
):
    """Ratified command (ADR-035 §5) — creates the FinancialContract
    (ACTIVE — legacy production truth) + issues the Invoice pair
    (``INV-{contract_id[:8].upper()}``, amount = base - discount + fee,
    balance = amount — legacy formulas preserved). Publishes
    ContractCreated + InvoiceIssued post-commit (ADR-035 §7)."""

    def __init__(
        self,
        contracts: FinancialContractRepository,
        invoices: InvoiceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        validator: _FinanceReferenceValidator,
        package_prices: GroupPackagePriceReadModel | None = None,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher
        self._validator = validator
        self._package_prices = package_prices

    def handle(
        self, command: CreateContractCommand
    ) -> Result[ContractDTO, Failure]:
        failure = self._validator.validate(
            command.tenant_id, command.enrollment_id
        )
        if failure is not None:
            return Result.failure(failure)
        existing = self._contracts.find_by_enrollment(
            command.tenant_id, command.enrollment_id
        )
        if existing is not None:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"A contract already exists for enrollment "
                        f"{command.enrollment_id}"
                    ),
                )
            )
        # S4 (F-DP-03) — capture the group's package price at contracting
        # time. The version id is the provenance; the amount is copied so
        # later version changes never rewrite this contract.
        book_fee = Decimal("0")
        book_version_id: str | None = None
        if self._package_prices is not None:
            resolution = self._package_prices.resolve(
                command.tenant_id,
                command.enrollment_id,
                datetime.now(UTC).date(),
            )
            if resolution is not None:
                if (
                    (resolution.currency or "").strip().upper()
                    != command.currency.strip().upper()
                ):
                    return Result.failure(
                        Failure(
                            code="VALIDATION",
                            message=(
                                f"Book package currency "
                                f"{resolution.currency} does not match the "
                                f"contract currency {command.currency}"
                            ),
                        )
                    )
                book_fee = resolution.amount
                book_version_id = resolution.version_id
        try:
            contract = FinancialContract.create(
                tenant_id=command.tenant_id,
                enrollment_id=command.enrollment_id,
                currency=command.currency,
                base_amount=command.base_amount,
                discount_amount=command.discount_amount,
                registration_fee=command.registration_fee,
                monthly_amount=command.monthly_amount,
                discount_reason=command.discount_reason,
                discount_actor_id=command.discount_actor_id,
                book_fee=book_fee if book_version_id else None,
                book_package_version_id=book_version_id,
            )
            if command.monthly_amount is None:
                # Legacy one-shot invoice — byte-for-byte prior behaviour
                # (ADR-048 §6: contracts without a monthly amount are
                # grandfathered and never billed monthly).
                total = (
                    command.base_amount
                    - command.discount_amount
                    + command.registration_fee
                    + book_fee
                )
                invoice = Invoice.create(
                    tenant_id=command.tenant_id,
                    contract_id=str(contract.id),
                    number=f"INV-{str(contract.id)[:8].upper()}",
                    due_date=command.due_date,
                    amount=total,
                    line_items=_invoice_line_items(
                        amount=total,
                        registration_fee=command.registration_fee,
                        book_fee=book_fee,
                    ),
                )
            else:
                # ADR-048 — the pro-rated first period plus the one-time
                # registration fee; the creation month is never double-billed
                # because IssuePeriodInvoices finds this row by period_start.
                invoice = _first_period_invoice(contract, command, book_fee)
        except (InvalidFinanceResultError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._contracts.add(contract)
        self._invoices.add(invoice)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, contract, invoice
        )
        return Result.success(
            _contract_dto(
                contract, invoices=(_invoice_dto(invoice),)
            )
        )


class IssuePeriodInvoicesHandler(
    CommandHandler[
        IssuePeriodInvoicesCommand, Result[BillingPeriodSummaryDTO, Failure]
    ]
):
    """ADR-048 (GC-1 = B) — issue one invoice per ACTIVE monthly contract
    for a calendar month.

    Idempotent at two levels: a ``(contract_id, period_start)`` read and
    the partial unique index ``uq_invoice_period_per_contract``. ``Q4``
    skips an enrollment that is not ACTIVE at issuance; ``Q8`` skips
    contracts without a monthly amount; ``Q9`` charges the registration fee
    once; ``Q5`` keeps the command manual but schedulable without a
    behaviour change. ``dry_run`` (``BQ-6``) returns the same summary
    without writing.
    """

    def __init__(
        self,
        contracts: FinancialContractRepository,
        invoices: InvoiceRepository,
        enrollments: EnrollmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._enrollments = enrollments
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(
        self, command: IssuePeriodInvoicesCommand
    ) -> Result[BillingPeriodSummaryDTO, Failure]:
        try:
            period_start, period_end = period_bounds(command.period)
        except (ValueError, TypeError) as e:
            return Result.failure(
                Failure(code="VALIDATION", message=str(e))
            )
        issue_date = datetime.now(UTC).date()
        due_date = issue_date + timedelta(days=15)
        created: list[Invoice] = []
        preview: list[BillingPeriodPreviewDTO] = []
        skipped_existing = 0
        skipped_not_active = 0
        for contract in self._contracts.list_by_tenant(command.tenant_id):
            if contract.status != ContractStatus.ACTIVE:
                continue
            if contract.monthly_amount is None:
                # Q8 — no monthly amount, no monthly billing.
                continue
            if (
                contract.created_at is not None
                and contract.created_at.date() > period_end
            ):
                # The contract did not exist yet in this period.
                continue
            enrollment = self._enrollments.get_by_id(
                contract.enrollment_id
            )
            if enrollment is None or not _is_active_enrollment(
                enrollment.status
            ):
                skipped_not_active += 1
                continue
            existing = self._invoices.find_by_contract_period(
                command.tenant_id, str(contract.id), period_start
            )
            if existing is not None:
                skipped_existing += 1
                continue
            activation = (
                contract.created_at.date()
                if contract.created_at is not None
                else period_start
            )
            net = contract.monthly_amount - contract.discount_amount
            prorated = prorated_amount(
                net, period_start, period_end, activation
            )
            if prorated is None:
                continue
            prior_invoices = self._invoices.list_by_contract(
                command.tenant_id, str(contract.id)
            )
            fee = (
                Decimal("0")
                if prior_invoices
                else contract.registration_fee
            )
            amount = clamp_money(prorated + fee)
            number = (
                f"INV-{str(contract.id)[:8].upper()}-{period_start:%Y%m}"
            )
            if command.dry_run:
                preview.append(
                    BillingPeriodPreviewDTO(
                        contract_id=str(contract.id),
                        number=number,
                        amount=amount,
                        due_date=due_date,
                        period_start=period_start,
                        period_end=period_end,
                    )
                )
                continue
            invoice = Invoice.create(
                tenant_id=command.tenant_id,
                contract_id=str(contract.id),
                number=number,
                due_date=due_date,
                amount=amount,
                period_start=period_start,
                period_end=period_end,
                line_items=_invoice_line_items(
                    amount=amount, registration_fee=fee
                ),
            )
            self._invoices.add(invoice)
            created.append(invoice)
        if created:
            # One commit for the whole batch (BQ-5); events post-commit.
            self._dispatcher.dispatch(
                self._uow, self._event_publisher, *created
            )
        return Result.success(
            BillingPeriodSummaryDTO(
                period=command.period,
                period_start=period_start,
                period_end=period_end,
                dry_run=command.dry_run,
                issued=len(created),
                skipped_existing=skipped_existing,
                skipped_not_active=skipped_not_active,
                invoices=tuple(_invoice_dto(i) for i in created),
                preview=tuple(preview),
            )
        )


class CancelContractHandler(
    CommandHandler[CancelContractCommand, Result[ContractDTO, Failure]]
):
    """Ratified command (ADR-035 §5) — ACTIVE -> CANCELLED (TERMINAL).

    Delete guard, ADR-040 §10 (BCMP-014 amendment): a contract with
    recorded payments can be cancelled ONLY when ratified refund
    records cover all payments on each invoice (per-invoice:
    SUM(refunds) >= SUM(payments) — RT-1/RT-6). The certified 409
    behavior is conditionalized, never removed: uncovered paid
    invoices still yield CONFLICT 409 exactly as before."""

    def __init__(
        self,
        contracts: FinancialContractRepository,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
        refunds: RefundRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._payments = payments
        self._refunds = refunds
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(
        self, command: CancelContractCommand
    ) -> Result[ContractDTO, Failure]:
        contract = self._contracts.get_by_id(
            FinancialContractId(command.contract_id)
        )
        if contract is None or contract.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("FinancialContract", command.contract_id)
            )
        invoices = self._invoices.list_by_contract(
            command.tenant_id, command.contract_id
        )
        for invoice in invoices:
            payments = self._payments.list_by_invoice(
                command.tenant_id, str(invoice.id)
            )
            if not payments:
                continue
            refunds = self._refunds.list_by_invoice(
                command.tenant_id, str(invoice.id)
            )
            paid_total = sum(p.amount for p in payments)
            refunded_total = sum(r.amount for r in refunds)
            if refunded_total < paid_total:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            f"Contract {command.contract_id} has "
                            f"uncovered recorded payments on invoice "
                            f"{invoice.id} (paid {paid_total}, refunded "
                            f"{refunded_total}) and cannot be cancelled"
                        ),
                    )
                )
        try:
            contract.cancel()
        except InvalidFinanceStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._contracts.update(contract)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, contract
        )
        return Result.success(
            _contract_dto(
                contract,
                invoices=tuple(
                    _invoice_dto(i) for i in invoices
                ),
            )
        )


class RecordPaymentHandler(
    CommandHandler[RecordPaymentCommand, Result[PaymentDTO, Failure]]
):
    """Ratified command (ADR-035 §5) — records a payment against an
    invoice: overpayment rejected (VALIDATION 400 — legacy
    ``PaymentAmountException`` parity); balance reduces; PAID exactly at
    balance == 0 (InvoiceSettled emitted). Publishes PaymentRecorded (+
    InvoiceSettled) post-commit.

    I-002: resolves the Invoice -> FinancialContract -> enrollment_id
    correlation chain and includes enrollment_id on PaymentRecorded
    (DOMAIN_EVENT_CATALOG alignment). PaymentRecorded is persisted to
    the Transactional Outbox; cross-BC delivery is handled by
    OutboxProcessor, NOT by this handler."""

    def __init__(
        self,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        contracts: FinancialContractRepository,
    ) -> None:
        self._invoices = invoices
        self._payments = payments
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher
        self._contracts = contracts

    def _resolve_enrollment_id(self, invoice: Invoice) -> str:
        """Resolve the enrollment correlation identity from the
        Invoice -> FinancialContract chain, refusing a cancelled contract.

        Both contract_id (Invoice) and enrollment_id (FinancialContract)
        are non-nullable — the chain is structurally guaranteed.

        ADR-035 §5: CANCELLED is terminal and voids the financial
        relationship. Cancellation does not restate its invoices (there is
        no ratified invoice-void path), so an invoice under a cancelled
        contract keeps its ``PENDING``/``PARTIALLY_PAID`` status and would
        otherwise accept a payment against a contract that no longer
        exists. The status is read here, inside the same transaction as the
        payment write, so the check and the write share one snapshot;
        a lifecycle violation is raised as ``InvalidFinanceStateError``,
        which maps to CONFLICT 409 — the certified lifecycle convention
        (``_handle_domain_error``)."""
        contract = self._contracts.get_by_id(
            FinancialContractId(invoice.contract_id)
        )
        if contract is None:
            raise InvalidFinanceResultError(
                f"FinancialContract {invoice.contract_id} not found "
                f"for Invoice {invoice.id}"
            )
        if contract.status == ContractStatus.CANCELLED:
            raise InvalidFinanceStateError(
                f"Cannot record a payment against Invoice {invoice.id}: "
                f"FinancialContract {contract.id} is CANCELLED"
            )
        return contract.enrollment_id

    def handle(
        self, command: RecordPaymentCommand
    ) -> Result[PaymentDTO, Failure]:
        invoice = self._invoices.get_by_id(
            InvoiceId(command.invoice_id)
        )
        if invoice is None or invoice.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Invoice", command.invoice_id)
            )
        try:
            method = PaymentMethod(command.method)
        except ValueError:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=f"Unknown payment method {command.method}",
                )
            )
        try:
            enrollment_id = self._resolve_enrollment_id(invoice)
            invoice.apply_payment(command.amount)
            payment = Payment.create(
                tenant_id=command.tenant_id,
                invoice_id=str(invoice.id),
                enrollment_id=enrollment_id,
                amount=command.amount,
                method=method,
                reference=command.reference,
            )
        except (InvalidFinanceResultError, InvalidFinanceStateError) as e:
            return Result.failure(_handle_domain_error(e))
        self._payments.add(payment)
        self._invoices.update(invoice)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, payment, invoice
        )
        return Result.success(_payment_dto(payment))


class GetContractByIdHandler(
    QueryHandler[GetContractByIdQuery, Result[ContractDTO, Failure]]
):
    def __init__(
        self,
        contracts: FinancialContractRepository,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._payments = payments

    def handle(
        self, query: GetContractByIdQuery
    ) -> Result[ContractDTO, Failure]:
        contract = self._contracts.get_by_id(
            FinancialContractId(query.contract_id)
        )
        if contract is None or contract.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("FinancialContract", query.contract_id)
            )
        return Result.success(
            _contract_with_invoices(
                contract, self._invoices, self._payments
            )
        )


class GetContractByEnrollmentHandler(
    QueryHandler[
        GetContractByEnrollmentQuery, Result[ContractDTO, Failure]
    ]
):
    """Ratified query (ADR-035 §5) — legacy router parity
    (GET /billing/enrollments/{id}/contract)."""

    def __init__(
        self,
        contracts: FinancialContractRepository,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._payments = payments

    def handle(
        self, query: GetContractByEnrollmentQuery
    ) -> Result[ContractDTO, Failure]:
        contract = self._contracts.find_by_enrollment(
            query.tenant_id, query.enrollment_id
        )
        if contract is None:
            return Result.failure(
                _not_found(
                    "FinancialContract for enrollment", query.enrollment_id
                )
            )
        return Result.success(
            _contract_with_invoices(
                contract, self._invoices, self._payments
            )
        )


class ListContractsHandler(
    QueryHandler[ListContractsQuery, Result[list[ContractDTO], Failure]]
):
    def __init__(
        self,
        contracts: FinancialContractRepository,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._payments = payments

    def handle(
        self, query: ListContractsQuery
    ) -> Result[list[ContractDTO], Failure]:
        contracts = self._contracts.list_by_tenant(query.tenant_id)
        return Result.success(
            [
                _contract_with_invoices(
                    c, self._invoices, self._payments
                )
                for c in contracts
            ]
        )


class GetInvoiceByIdHandler(
    QueryHandler[GetInvoiceByIdQuery, Result[InvoiceDTO, Failure]]
):
    def __init__(
        self,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
    ) -> None:
        self._invoices = invoices
        self._payments = payments

    def handle(
        self, query: GetInvoiceByIdQuery
    ) -> Result[InvoiceDTO, Failure]:
        invoice = self._invoices.get_by_id(
            InvoiceId(query.invoice_id)
        )
        if invoice is None or invoice.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("Invoice", query.invoice_id)
            )
        return Result.success(
            _invoice_dto(
                invoice,
                payments=tuple(
                    _payment_dto(p)
                    for p in self._payments.list_by_invoice(
                        query.tenant_id, query.invoice_id
                    )
                ),
            )
        )


class ListInvoicesHandler(
    QueryHandler[ListInvoicesQuery, Result[list[InvoiceDTO], Failure]]
):
    def __init__(
        self,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
    ) -> None:
        self._invoices = invoices
        self._payments = payments

    def handle(
        self, query: ListInvoicesQuery
    ) -> Result[list[InvoiceDTO], Failure]:
        invoices = self._invoices.list_by_tenant(query.tenant_id)
        return Result.success(
            [
                _invoice_dto(
                    i,
                    payments=tuple(
                        _payment_dto(p)
                        for p in self._payments.list_by_invoice(
                            query.tenant_id, str(i.id)
                        )
                    ),
                )
                for i in invoices
            ]
        )


class ListInvoicesByContractHandler(
    QueryHandler[
        ListInvoicesByContractQuery, Result[list[InvoiceDTO], Failure]
    ]
):
    def __init__(
        self,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
    ) -> None:
        self._invoices = invoices
        self._payments = payments

    def handle(
        self, query: ListInvoicesByContractQuery
    ) -> Result[list[InvoiceDTO], Failure]:
        invoices = self._invoices.list_by_contract(
            query.tenant_id, query.contract_id
        )
        return Result.success(
            [
                _invoice_dto(
                    i,
                    payments=tuple(
                        _payment_dto(p)
                        for p in self._payments.list_by_invoice(
                            query.tenant_id, str(i.id)
                        )
                    ),
                )
                for i in invoices
            ]
        )


class ListPaymentsByInvoiceHandler(
    QueryHandler[
        ListPaymentsByInvoiceQuery, Result[list[PaymentDTO], Failure]
    ]
):
    def __init__(self, payments: PaymentRepository) -> None:
        self._payments = payments

    def handle(
        self, query: ListPaymentsByInvoiceQuery
    ) -> Result[list[PaymentDTO], Failure]:
        payments = self._payments.list_by_invoice(
            query.tenant_id, query.invoice_id
        )
        return Result.success([_payment_dto(p) for p in payments])


class ListStudentAccountsHandler(
    QueryHandler[
        ListStudentAccountsQuery, Result[list[StudentAccountDTO], Failure]
    ]
):
    """ACT-11 read model — GET /finance/student-accounts.

    Aggregates in SQL what the Student Accounts screen used to join on the
    client: course price, paid and remaining, one row per contract. It
    reads; it never writes, so it takes no unit of work and no event
    publisher, and Finance stays single-writer.

    It computes nothing the certified chain does not already support. No
    outstanding, ageing, overdue, delinquency, reminder or pro-rated
    figure appears here — each is blocked by GD-1 (GOV-04) — and no total
    spans contracts, students or families (GOV-02, GOV-10, OD-8)."""

    def __init__(self, accounts: StudentAccountReadModel) -> None:
        self._accounts = accounts

    def handle(
        self, query: ListStudentAccountsQuery
    ) -> Result[list[StudentAccountDTO], Failure]:
        return Result.success(
            self._accounts.list_by_tenant(query.tenant_id)
        )


class CreateRefundHandler(
    CommandHandler[CreateRefundCommand, Result[CreateRefundResult, Failure]]
):
    """Ratified command (ADR-040 §11) — records the refund fact.

    Enforces (in order):
    - A-7 idempotency-key replay -> returns the existing record
      (replayed=True; no new event, no new row);
    - tenant parity 404 for the referenced invoice and its contract;
    - ADR-040 §10 scope: refunds only on ACTIVE contracts (post-cancel
      refunds NOT SUPPORTED -> CONFLICT 409, lifecycle convention);
    - RT-1 refundable = SUM(payments) - SUM(prior refunds) per invoice;
      zero-payment invoice -> refundable 0 -> NOT SUPPORTED (VALIDATION
      400, ADR-040 §9); amount > refundable -> VALIDATION 400 (A-2,
      legacy ``PaymentAmountException`` parity);
    - domain guards: amount > 0 (A-1), reason required (RT-3/A-9).

    Load -> Execute -> Save -> Dispatch (certified pattern): the refund
    is inserted and RefundRecorded is published post-commit."""

    def __init__(
        self,
        contracts: FinancialContractRepository,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
        refunds: RefundRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._payments = payments
        self._refunds = refunds
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(
        self, command: CreateRefundCommand
    ) -> Result[CreateRefundResult, Failure]:
        existing = self._refunds.find_by_idempotency_key(
            command.tenant_id, command.idempotency_key
        )
        if existing is not None:
            return Result.success(
                CreateRefundResult(dto=_refund_dto(existing), replayed=True)
            )
        invoice = self._invoices.get_by_id(
            InvoiceId(command.invoice_id)
        )
        if invoice is None or invoice.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Invoice", command.invoice_id)
            )
        contract = self._contracts.get_by_id(
            FinancialContractId(invoice.contract_id)
        )
        if contract is None or contract.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found(
                    "FinancialContract", invoice.contract_id
                )
            )
        if contract.status.value != "ACTIVE":
            # ADR-040 §10 — refunds are the money-out side of the
            # cancellation path: only ACTIVE contracts admit refunds;
            # post-cancel refund creation is NOT SUPPORTED in v1.1
            # (lifecycle violation -> 409, certified convention).
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Refunds are only supported for ACTIVE contracts "
                        f"(contract {contract.id} is {contract.status.value})"
                    ),
                )
            )
        payments = self._payments.list_by_invoice(
            command.tenant_id, str(invoice.id)
        )
        prior_refunds = self._refunds.list_by_invoice(
            command.tenant_id, str(invoice.id)
        )
        if command.payment_id is not None:
            payment = next(
                (
                    p for p in payments
                    if str(p.id) == command.payment_id
                ),
                None,
            )
            if payment is None:
                return Result.failure(
                    _not_found("Payment", command.payment_id)
                )
            payment_refunded = sum(
                r.amount
                for r in prior_refunds
                if r.payment_id == command.payment_id
            )
            payment_refundable = payment.amount - payment_refunded
            if command.amount > payment_refundable:
                return Result.failure(
                    Failure(
                        code="VALIDATION",
                        message=(
                            f"Refund amount {command.amount} exceeds the "
                            f"payment's refundable amount "
                            f"{payment_refundable}"
                        ),
                    )
                )
        paid_total = sum(p.amount for p in payments)
        refunded_total = sum(r.amount for r in prior_refunds)
        refundable = paid_total - refunded_total
        if refundable <= 0:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=(
                        f"Invoice {invoice.id} has no refundable balance "
                        f"(paid {paid_total}, already refunded "
                        f"{refunded_total})"
                    ),
                )
            )
        if command.amount > refundable:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=(
                        f"Refund amount {command.amount} exceeds the "
                        f"refundable amount {refundable}"
                    ),
                )
            )
        try:
            refund = Refund.create(
                tenant_id=command.tenant_id,
                contract_id=str(contract.id),
                invoice_id=str(invoice.id),
                amount=command.amount,
                reason=command.reason,
                reason_code=command.reason_code,
                created_by=command.created_by,
                payment_id=command.payment_id,
                idempotency_key=command.idempotency_key,
                return_method=command.return_method,
                external_reference=command.external_reference,
            )
        except InvalidFinanceResultError as e:
            return Result.failure(_handle_domain_error(e))
        self._refunds.add(refund)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, refund
        )
        return Result.success(
            CreateRefundResult(dto=_refund_dto(refund), replayed=False)
        )


class GetRefundByIdHandler(
    QueryHandler[GetRefundByIdQuery, Result[RefundDTO, Failure]]
):
    """Ratified query (ADR-040 §13) — GET /finance/refunds/{id}.

    Tenant parity: cross-tenant -> 404 (handler; the API layer probes
    ownership first -> 403, ID-008A)."""

    def __init__(self, refunds: RefundRepository) -> None:
        self._refunds = refunds

    def handle(
        self, query: GetRefundByIdQuery
    ) -> Result[RefundDTO, Failure]:
        refund = self._refunds.get_by_id(RefundId(query.refund_id))
        if refund is None or refund.tenant_id != query.tenant_id:
            return Result.failure(_not_found("Refund", query.refund_id))
        return Result.success(_refund_dto(refund))


class ListRefundsByInvoiceHandler(
    QueryHandler[
        ListRefundsByInvoiceQuery, Result[list[RefundDTO], Failure]
    ]
):
    """Ratified query (ADR-040 §13) —
    GET /finance/invoices/{id}/refunds."""

    def __init__(self, refunds: RefundRepository) -> None:
        self._refunds = refunds

    def handle(
        self, query: ListRefundsByInvoiceQuery
    ) -> Result[list[RefundDTO], Failure]:
        refunds = self._refunds.list_by_invoice(
            query.tenant_id, query.invoice_id
        )
        return Result.success([_refund_dto(r) for r in refunds])


class ListRefundsByContractHandler(
    QueryHandler[
        ListRefundsByContractQuery, Result[list[RefundDTO], Failure]
    ]
):
    """Ratified query (ADR-040 §13) —
    GET /finance/contracts/{id}/refunds."""

    def __init__(self, refunds: RefundRepository) -> None:
        self._refunds = refunds

    def handle(
        self, query: ListRefundsByContractQuery
    ) -> Result[list[RefundDTO], Failure]:
        refunds = self._refunds.list_by_contract(
            query.tenant_id, query.contract_id
        )
        return Result.success([_refund_dto(r) for r in refunds])


# ---------------------------------------------------------------------------
# ADR-049 / ADR-050 — billing accounts and payment allocation
# ---------------------------------------------------------------------------


def _billing_account_dto(
    account: BillingAccount,
    *,
    members: list[str],
    derived_credit: Decimal,
) -> BillingAccountDTO:
    return BillingAccountDTO(
        id=str(account.id),
        tenant_id=account.tenant_id,
        currency=account.currency,
        label=account.label,
        status=account.status,
        members=tuple(members),
        derived_credit=derived_credit,
        created_at=account.created_at,
        closed_at=account.closed_at,
    )


def _allocation_dto(allocation: PaymentAllocation) -> PaymentAllocationDTO:
    return PaymentAllocationDTO(
        id=str(allocation.id),
        tenant_id=allocation.tenant_id,
        billing_account_id=allocation.billing_account_id,
        invoice_id=allocation.invoice_id,
        amount=allocation.amount,
        actor_id=allocation.actor_id,
        reason=allocation.reason,
        created_at=allocation.created_at,
        reversal_of_id=allocation.reversal_of_id,
    )


def _load_account_dto(
    accounts: BillingAccountRepository, account: BillingAccount
) -> BillingAccountDTO:
    return _billing_account_dto(
        account,
        members=accounts.list_members(
            account.tenant_id, str(account.id)
        ),
        derived_credit=accounts.derived_credit(
            account.tenant_id, str(account.id)
        ),
    )


class CreateBillingAccountHandler(
    CommandHandler[CreateBillingAccountCommand, Result[BillingAccountDTO, Failure]]
):
    """ADR-049 §3.1 — open the account and enrol its initial students.

    Each student is checked same-tenant at the reference boundary
    (``StudentReferenceProbe``); Finance reads no academic state. The
    account stores no balance (D-4): the DTO carries the derived credit,
    which is zero until the first account payment.
    """

    def __init__(
        self,
        accounts: BillingAccountRepository,
        students: StudentReferenceProbe,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._accounts = accounts
        self._students = students
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(
        self, command: CreateBillingAccountCommand
    ) -> Result[BillingAccountDTO, Failure]:
        members: list[str] = []
        for student_id in command.member_student_ids:
            if student_id not in members:
                members.append(student_id)
        for student_id in members:
            if not self._students.exists(command.tenant_id, student_id):
                return Result.failure(
                    Failure(
                        code="NOT_FOUND",
                        message=f"Student {student_id} not found",
                    )
                )
        try:
            account = BillingAccount.create(
                tenant_id=command.tenant_id,
                label=command.label,
                currency=command.currency,
            )
        except InvalidFinanceResultError as e:
            return Result.failure(_handle_domain_error(e))
        self._accounts.add(account)
        for student_id in members:
            self._accounts.add_member(
                command.tenant_id, str(account.id), student_id
            )
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, account
        )
        return Result.success(
            _billing_account_dto(
                account, members=members, derived_credit=Decimal("0")
            )
        )


class AddBillingAccountMemberHandler(
    CommandHandler[
        AddBillingAccountMemberCommand, Result[BillingAccountDTO, Failure]
    ]
):
    """ADR-049 §3.2 — membership is a row, not an aggregate change."""

    def __init__(
        self,
        accounts: BillingAccountRepository,
        students: StudentReferenceProbe,
        uow: UnitOfWork,
    ) -> None:
        self._accounts = accounts
        self._students = students
        self._uow = uow

    def handle(
        self, command: AddBillingAccountMemberCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account = self._accounts.get_by_id(
            BillingAccountId(command.billing_account_id)
        )
        if account is None or account.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("BillingAccount", command.billing_account_id)
            )
        if account.status is not BillingAccountStatus.OPEN:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message="Cannot add a member to a CLOSED billing account",
                )
            )
        if not self._students.exists(command.tenant_id, command.student_id):
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Student {command.student_id} not found",
                )
            )
        if self._accounts.has_member(
            command.tenant_id, str(account.id), command.student_id
        ):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Student {command.student_id} is already a member "
                        "of this billing account"
                    ),
                )
            )
        self._accounts.add_member(
            command.tenant_id, str(account.id), command.student_id
        )
        self._uow.commit()
        return Result.success(_load_account_dto(self._accounts, account))


class RemoveBillingAccountMemberHandler(
    CommandHandler[
        RemoveBillingAccountMemberCommand, Result[BillingAccountDTO, Failure]
    ]
):
    def __init__(
        self, accounts: BillingAccountRepository, uow: UnitOfWork
    ) -> None:
        self._accounts = accounts
        self._uow = uow

    def handle(
        self, command: RemoveBillingAccountMemberCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account = self._accounts.get_by_id(
            BillingAccountId(command.billing_account_id)
        )
        if account is None or account.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("BillingAccount", command.billing_account_id)
            )
        if account.status is not BillingAccountStatus.OPEN:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        "Cannot remove a member from a CLOSED billing "
                        "account"
                    ),
                )
            )
        removed = self._accounts.remove_member(
            command.tenant_id, str(account.id), command.student_id
        )
        if not removed:
            return Result.failure(
                _not_found("Member", command.student_id)
            )
        self._uow.commit()
        return Result.success(_load_account_dto(self._accounts, account))


class CloseBillingAccountHandler(
    CommandHandler[CloseBillingAccountCommand, Result[BillingAccountDTO, Failure]]
):
    """ADR-049 §5 / ``I-6`` — close only when derived credit is zero."""

    def __init__(
        self,
        accounts: BillingAccountRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._accounts = accounts
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(
        self, command: CloseBillingAccountCommand
    ) -> Result[BillingAccountDTO, Failure]:
        account = self._accounts.get_by_id(
            BillingAccountId(command.billing_account_id)
        )
        if account is None or account.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("BillingAccount", command.billing_account_id)
            )
        self._accounts.lock(str(account.id))
        credit = self._accounts.derived_credit(
            command.tenant_id, str(account.id)
        )
        try:
            account.close(derived_credit=credit)
        except (InvalidFinanceStateError, InvalidFinanceResultError) as e:
            return Result.failure(_handle_domain_error(e))
        self._accounts.update(account)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, account
        )
        return Result.success(
            _load_account_dto(self._accounts, account)
        )


class RecordAccountPaymentHandler(
    CommandHandler[RecordAccountPaymentCommand, Result[PaymentDTO, Failure]]
):
    """ADR-049 §3.3 — money into the account; NO invoice balance moves
    (``I-2``). Emits ``BillingAccountPaymentRecorded``; the invoice-bound
    ``PaymentRecorded`` contract is untouched."""

    def __init__(
        self,
        accounts: BillingAccountRepository,
        payments: PaymentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._accounts = accounts
        self._payments = payments
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(
        self, command: RecordAccountPaymentCommand
    ) -> Result[PaymentDTO, Failure]:
        account = self._accounts.get_by_id(
            BillingAccountId(command.billing_account_id)
        )
        if account is None or account.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("BillingAccount", command.billing_account_id)
            )
        if account.status is not BillingAccountStatus.OPEN:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        "Cannot record a payment against a CLOSED billing "
                        "account"
                    ),
                )
            )
        try:
            method = PaymentMethod(command.method)
            payment = Payment.record_for_account(
                tenant_id=command.tenant_id,
                billing_account_id=str(account.id),
                amount=command.amount,
                method=method,
                reference=command.reference,
            )
        except ValueError:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=f"Unknown payment method {command.method}",
                )
            )
        except InvalidFinanceResultError as e:
            return Result.failure(_handle_domain_error(e))
        self._payments.add(payment)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, payment
        )
        return Result.success(_payment_dto(payment))


class GetAllocationProposalHandler(
    QueryHandler[
        GetAllocationProposalQuery, Result[AllocationProposalDTO, Failure]
    ]
):
    """ADR-050 ``A-7`` — automatic FIFO proposal, manual confirmation.

    Read-only: it applies the proposal in memory only. The confirmed
    writes happen in ``AllocatePaymentHandler`` (option ``C``,
    ``F-DP-02``).
    """

    def __init__(
        self,
        accounts: BillingAccountRepository,
        candidates: AllocationProposalReadModel,
    ) -> None:
        self._accounts = accounts
        self._candidates = candidates

    def handle(
        self, query: GetAllocationProposalQuery
    ) -> Result[AllocationProposalDTO, Failure]:
        account = self._accounts.get_by_id(
            BillingAccountId(query.billing_account_id)
        )
        if account is None or account.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("BillingAccount", query.billing_account_id)
            )
        if account.status is not BillingAccountStatus.OPEN:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message="Cannot propose allocations for a CLOSED account",
                )
            )
        credit = self._accounts.derived_credit(
            query.tenant_id, str(account.id)
        )
        members = self._accounts.list_members(
            query.tenant_id, str(account.id)
        )
        candidates = self._candidates.list_candidates(
            query.tenant_id, members, account.currency
        )
        lines: list[AllocationProposalLineDTO] = []
        remaining = credit
        for candidate in candidates:
            if remaining <= 0:
                break
            proposed = min(remaining, candidate.balance)
            if proposed <= 0:
                continue
            lines.append(
                AllocationProposalLineDTO(
                    invoice_id=candidate.invoice_id,
                    number=candidate.number,
                    due_date=candidate.due_date,
                    balance=candidate.balance,
                    proposed_amount=proposed,
                )
            )
            remaining -= proposed
        return Result.success(
            AllocationProposalDTO(
                billing_account_id=str(account.id),
                available_credit=credit,
                remaining_credit=remaining,
                lines=tuple(lines),
            )
        )


class AllocatePaymentHandler(
    CommandHandler[AllocatePaymentCommand, Result[PaymentAllocationDTO, Failure]]
):
    """ADR-050 ``A-1…A-9`` — apply confirmed account credit to one
    invoice. Every guard is evaluated inside the same transaction as the
    write; the account row lock serializes concurrent allocations."""

    def __init__(
        self,
        accounts: BillingAccountRepository,
        allocations: PaymentAllocationRepository,
        invoices: InvoiceRepository,
        contracts: FinancialContractRepository,
        enrollments: EnrollmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._accounts = accounts
        self._allocations = allocations
        self._invoices = invoices
        self._contracts = contracts
        self._enrollments = enrollments
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(
        self, command: AllocatePaymentCommand
    ) -> Result[PaymentAllocationDTO, Failure]:
        account = self._accounts.get_by_id(
            BillingAccountId(command.billing_account_id)
        )
        if account is None or account.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("BillingAccount", command.billing_account_id)
            )
        if account.status is not BillingAccountStatus.OPEN:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message="Cannot allocate from a CLOSED billing account",
                )
            )
        self._accounts.lock(str(account.id))
        invoice = self._invoices.get_by_id(InvoiceId(command.invoice_id))
        if invoice is None or invoice.tenant_id != command.tenant_id:
            return Result.failure(_not_found("Invoice", command.invoice_id))
        if invoice.status is InvoiceStatus.CANCELLED:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message="Cannot allocate to a CANCELLED invoice",
                )
            )
        contract = self._contracts.get_by_id(
            FinancialContractId(invoice.contract_id)
        )
        if contract is None or contract.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("FinancialContract", invoice.contract_id)
            )
        if contract.status == ContractStatus.CANCELLED:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        "Cannot allocate to an invoice under a CANCELLED "
                        "contract"
                    ),
                )
            )
        if contract.currency != account.currency:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=(
                        f"Account currency {account.currency} does not match "
                        f"invoice currency {contract.currency}"
                    ),
                )
            )
        enrollment = self._enrollments.get_by_id(
            contract.enrollment_id
        )
        if enrollment is None or enrollment.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Enrollment", contract.enrollment_id)
            )
        if not self._accounts.has_member(
            command.tenant_id, str(account.id), enrollment.student_id
        ):
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=(
                        f"Student {enrollment.student_id} is not a member of "
                        "this billing account"
                    ),
                )
            )
        credit = self._accounts.derived_credit(
            command.tenant_id, str(account.id)
        )
        if command.amount > credit:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message=(
                        f"Allocation {command.amount} exceeds available "
                        f"credit {credit}"
                    ),
                )
            )
        try:
            allocation = PaymentAllocation.create(
                tenant_id=command.tenant_id,
                billing_account_id=str(account.id),
                invoice_id=str(invoice.id),
                amount=command.amount,
                actor_id=command.actor_id,
                reason=command.reason,
            )
            invoice.apply_payment(command.amount)
        except (InvalidFinanceResultError, InvalidFinanceStateError) as e:
            return Result.failure(_handle_domain_error(e))
        self._allocations.add(allocation)
        self._invoices.update(invoice)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, allocation, invoice
        )
        return Result.success(_allocation_dto(allocation))


class ReverseAllocationHandler(
    CommandHandler[ReverseAllocationCommand, Result[PaymentAllocationDTO, Failure]]
):
    """ADR-050 ``A-5`` / ``A-I-8`` — undo an allocation with a new
    audited row; the original is never edited or deleted."""

    def __init__(
        self,
        allocations: PaymentAllocationRepository,
        invoices: InvoiceRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._allocations = allocations
        self._invoices = invoices
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(
        self, command: ReverseAllocationCommand
    ) -> Result[PaymentAllocationDTO, Failure]:
        original = self._allocations.get_by_id(
            PaymentAllocationId(command.allocation_id)
        )
        if original is None or original.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("PaymentAllocation", command.allocation_id)
            )
        if original.reversal_of_id is not None:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message="A reversal row cannot be reversed",
                )
            )
        if self._allocations.find_reversal_of(
            command.tenant_id, str(original.id)
        ) is not None:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Allocation {original.id} is already reversed"
                    ),
                )
            )
        invoice = self._invoices.get_by_id(
            InvoiceId(original.invoice_id)
        )
        if invoice is None or invoice.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Invoice", original.invoice_id)
            )
        try:
            invoice.reverse_allocation(original.amount)
            reversal = PaymentAllocation.create_reversal(
                original,
                actor_id=command.actor_id,
                reason=command.reason,
            )
        except (InvalidFinanceResultError, InvalidFinanceStateError) as e:
            return Result.failure(_handle_domain_error(e))
        self._allocations.add(reversal)
        self._invoices.update(invoice)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, reversal
        )
        return Result.success(_allocation_dto(reversal))


class ListBillingAccountsHandler(
    QueryHandler[ListBillingAccountsQuery, Result[list[BillingAccountDTO], Failure]]
):
    def __init__(self, accounts: BillingAccountRepository) -> None:
        self._accounts = accounts

    def handle(
        self, query: ListBillingAccountsQuery
    ) -> Result[list[BillingAccountDTO], Failure]:
        accounts = self._accounts.list_by_tenant(query.tenant_id)
        return Result.success(
            [_load_account_dto(self._accounts, a) for a in accounts]
        )


class GetBillingAccountByIdHandler(
    QueryHandler[GetBillingAccountByIdQuery, Result[BillingAccountDTO, Failure]]
):
    def __init__(self, accounts: BillingAccountRepository) -> None:
        self._accounts = accounts

    def handle(
        self, query: GetBillingAccountByIdQuery
    ) -> Result[BillingAccountDTO, Failure]:
        account = self._accounts.get_by_id(
            BillingAccountId(query.billing_account_id)
        )
        if account is None or account.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("BillingAccount", query.billing_account_id)
            )
        return Result.success(_load_account_dto(self._accounts, account))


class ListAllocationsByAccountHandler(
    QueryHandler[
        ListAllocationsByAccountQuery,
        Result[list[PaymentAllocationDTO], Failure],
    ]
):
    def __init__(
        self,
        accounts: BillingAccountRepository,
        allocations: PaymentAllocationRepository,
    ) -> None:
        self._accounts = accounts
        self._allocations = allocations

    def handle(
        self, query: ListAllocationsByAccountQuery
    ) -> Result[list[PaymentAllocationDTO], Failure]:
        account = self._accounts.get_by_id(
            BillingAccountId(query.billing_account_id)
        )
        if account is None or account.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("BillingAccount", query.billing_account_id)
            )
        rows = self._allocations.list_by_account(
            query.tenant_id, str(account.id)
        )
        return Result.success([_allocation_dto(r) for r in rows])


# ---------------------------------------------------------------------------
# S5 (F-DP-04) — book sales
# ---------------------------------------------------------------------------


def _book_sale_dto(sale: BookSale) -> BookSaleDTO:
    return BookSaleDTO(
        id=str(sale.id),
        tenant_id=sale.tenant_id,
        student_id=sale.student_id,
        enrollment_id=sale.enrollment_id,
        contract_id=sale.contract_id,
        invoice_id=sale.invoice_id,
        currency=sale.currency,
        total_amount=sale.total_amount,
        sold_at=sale.sold_at,
        sold_by=sale.sold_by,
        created_at=sale.created_at,
        items=tuple(
            BookSaleItemDTO(
                product_entity_id=item.product_entity_id,
                product_version_id=item.product_version_id,
                product_name=item.product_name,
                quantity=item.quantity,
                unit_amount=item.unit_amount,
                line_amount=item.line_amount,
            )
            for item in sale.items
        ),
    )


class RecordBookSaleHandler(
    CommandHandler[RecordBookSaleCommand, Result[BookSaleDTO, Failure]]
):
    """S5 (F-DP-04) — record books sold on an existing contract.

    The sale is one financial obligation expressed as a BOOKS-only
    invoice on the enrollment's ACTIVE contract. Each product must resolve
    to a current version of the enrollment group's level (else 422); the
    unit price comes from the request and is captured on the line. No
    stock is moved and no catalogue price is read.
    """

    def __init__(
        self,
        contracts: FinancialContractRepository,
        invoices: InvoiceRepository,
        sales: BookSaleRepository,
        enrollments: EnrollmentRepository,
        catalog: BookSaleCatalogReadModel,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._sales = sales
        self._enrollments = enrollments
        self._catalog = catalog
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(
        self, command: RecordBookSaleCommand
    ) -> Result[BookSaleDTO, Failure]:
        enrollment = self._enrollments.get_by_id(command.enrollment_id)
        if enrollment is None or enrollment.school_id != command.tenant_id:
            return Result.failure(
                _not_found("Enrollment", command.enrollment_id)
            )
        contract = self._contracts.find_by_enrollment(
            command.tenant_id, command.enrollment_id
        )
        if contract is None:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Enrollment {command.enrollment_id} has no "
                        f"financial contract"
                    ),
                )
            )
        if contract.status != ContractStatus.ACTIVE:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Book sales need an ACTIVE contract "
                        f"(contract {contract.id} is {contract.status.value})"
                    ),
                )
            )
        if not command.items:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message="A book sale needs at least one item",
                )
            )
        group_level = self._catalog.group_level(
            command.tenant_id, command.enrollment_id
        )
        if group_level is None:
            return Result.failure(
                Failure(
                    code="UNPROCESSABLE",
                    message=(
                        "The enrollment has no group level; a book sale "
                        "needs a group with a level"
                    ),
                )
            )
        sale_items: list[BookSaleItem] = []
        for requested in command.items:
            product = self._catalog.resolve_product(
                command.tenant_id,
                requested.product_entity_id,
                datetime.now(UTC).date(),
            )
            if product is None:
                return Result.failure(
                    Failure(
                        code="UNPROCESSABLE",
                        message=(
                            f"Book product {requested.product_entity_id} "
                            f"has no current version in this tenant"
                        ),
                    )
                )
            if product.level_id != group_level:
                return Result.failure(
                    Failure(
                        code="UNPROCESSABLE",
                        message=(
                            f"Book product {requested.product_entity_id} "
                            f"does not belong to the group's level "
                            f"{group_level}"
                        ),
                    )
                )
            sale_items.append(
                BookSaleItem(
                    product_entity_id=product.product_entity_id,
                    product_version_id=product.version_id,
                    product_name=product.name,
                    quantity=requested.quantity,
                    unit_amount=requested.unit_amount,
                )
            )
        sale_id = BookSaleId(str(uuid.uuid4()))
        invoice_number = (
            f"INV-{str(contract.id)[:8].upper()}-B{str(sale_id)[:12].upper()}"
        )
        try:
            invoice = Invoice.create(
                tenant_id=command.tenant_id,
                contract_id=str(contract.id),
                number=invoice_number,
                due_date=datetime.now(UTC).date(),
                amount=sum(
                    (i.line_amount for i in sale_items), Decimal("0")
                ).quantize(Decimal("0.01")),
                line_items=tuple(
                    InvoiceLineItem(
                        line_type=InvoiceLineType.BOOKS,
                        amount=i.line_amount,
                        description=(
                            f"{i.product_name} x{i.quantity}"
                        )[:200],
                    )
                    for i in sale_items
                ),
            )
            sale = BookSale.create(
                tenant_id=command.tenant_id,
                student_id=enrollment.student_id,
                enrollment_id=command.enrollment_id,
                contract_id=str(contract.id),
                invoice_id=str(invoice.id),
                currency=contract.currency,
                items=tuple(sale_items),
                sold_by=command.sold_by,
                book_sale_id=sale_id,
            )
        except (InvalidFinanceResultError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._sales.add(sale)
        self._invoices.add(invoice)
        self._dispatcher.dispatch(
            self._uow, self._event_publisher, sale, invoice
        )
        return Result.success(_book_sale_dto(sale))


class GetBookSaleByIdHandler(
    QueryHandler[GetBookSaleByIdQuery, Result[BookSaleDTO, Failure]]
):
    def __init__(self, sales: BookSaleRepository) -> None:
        self._sales = sales

    def handle(
        self, query: GetBookSaleByIdQuery
    ) -> Result[BookSaleDTO, Failure]:
        sale = self._sales.get_by_id(BookSaleId(query.book_sale_id))
        if sale is None or sale.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("BookSale", query.book_sale_id)
            )
        return Result.success(_book_sale_dto(sale))


class ListBookSalesHandler(
    QueryHandler[ListBookSalesQuery, Result[list[BookSaleDTO], Failure]]
):
    def __init__(self, sales: BookSaleRepository) -> None:
        self._sales = sales

    def handle(
        self, query: ListBookSalesQuery
    ) -> Result[list[BookSaleDTO], Failure]:
        rows = self._sales.list_by_tenant(
            query.tenant_id, query.enrollment_id
        )
        return Result.success([_book_sale_dto(r) for r in rows])