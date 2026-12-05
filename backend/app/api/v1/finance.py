"""Finance API — Accounts Receivable bounded context (BCMP-008, ADR-035).

Replace of the dead legacy ``/billing`` surface (never mounted — "Legacy
billing has model issues"; zero runtime consumers; the "model issues" are
resolved by construction — the BC writes through core-table shapes +
additive columns, zero data rewrite). Adds 10 ratified endpoints:

  GET  /finance/contracts                        (finance.contract_view)
  POST /finance/contracts                        (finance.contract_create
                                                  + finance.invoice_create)
  GET  /finance/contracts/{id}                   (finance.contract_view  + ownership probe)
  POST /finance/contracts/{id}/cancel            (finance.contract_cancel)
  GET  /finance/enrollments/{enrollment_id}/contract  (finance.contract_view)
  GET  /finance/invoices                         (finance.invoice_view)
  GET  /finance/invoices/{id}                    (finance.invoice_view  + ownership probe)
  GET  /finance/contracts/{id}/invoices          (finance.invoice_view)
  POST /finance/invoices/{id}/payments           (finance.payment_record)
  GET  /finance/invoices/{id}/payments           (finance.payment_view)
  POST /finance/refunds                          (finance.refund_create)
  GET  /finance/refunds/{id}                     (finance.refund_view + ownership probe)
  GET  /finance/invoices/{id}/refunds            (finance.refund_view + ownership probe)
  GET  /finance/contracts/{id}/refunds           (finance.refund_view + ownership probe)
  GET  /finance/student-accounts                 (finance.contract_view
                                                  + finance.invoice_view)

ACT-11 adds the last route above: a READ-ONLY per-contract money
aggregate, replacing a client-side join. It writes nothing and introduces
no business rule; the prohibitions it operates under (no overdue/ageing/
delinquency figure, no line items, no payer, no grain above the contract)
are recorded in verification/ACT_11_ENGINEERING_AUTHORIZATION_STUDENT_
ACCOUNT_AGGREGATE.md.

ADR-049 / ADR-050 (S2 + S3) add the collection-side surface — billing
accounts and payment allocation (11 routes below). Account credit is
DERIVED, never stored, and is not an AR figure (ADR-049 §3.4/§3.7). No
account refund, no automatic receipt, no guardian financial field
(FINANCE-S2-S3-IMPLEMENTATION-AUTHORIZATION-BRIEF-2026-12-05 §8).

BCMP-014 refund surface (ADR-040 §13): POST /finance/refunds records
the money-out fact (idempotency-key replay -> 200 same record); NO
DELETE refund route and no update surface — refunds are immutable
facts; invoice status stays UNCHANGED (RT-5); recording-only (RT-4 —
no money execution).

Patterns (BCMP-005/006/007 precedent):
  * every endpoint permission-gated (``finance.contract_view/create/
    cancel`` + ``finance.invoice_view/create`` + ``finance.payment_view/
    record`` + ``finance.refund_view/create`` (BCMP-014) — ADR-035 §10 /
    ADR-040 §14; NO delete permissions — CANCELLED/PAID/refunds are
    terminal/immutable)
  * tenant-scoped repositories (ADR-028 §9 / ADR-027) + ownership probes:
    cross-tenant finance access is 403 (ID-008A), never 404, never data
  * error mapping: NOT_FOUND->404 (contract/invoice/enrollment parity),
    VALIDATION->400 (negative total / overpayment / bad method),
    CONFLICT->409 (duplicate contract per enrollment, lifecycle
    violations, payment-guarded cancel)
  * lifecycle (ADR-035 §5 only): contract ACTIVE -> CANCELLED (terminal;
    created ACTIVE — legacy truth); invoice PENDING -> PARTIALLY_PAID ->
    PAID driven by payment application
  * ``school_id`` mirrors ``tenant_id`` in responses (zero translation,
    ADR-027); the ConcurrencyToken ``version`` is never exposed (ADR-028
    P4)
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Path
from fastapi import status as http_status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.finance.commands import (
    AddBillingAccountMemberCommand,
    AllocatePaymentCommand,
    BookSaleItemInput,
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
    BillingAccountDTO,
    BillingPeriodSummaryDTO,
    BookSaleDTO,
    ContractDTO,
    InvoiceDTO,
    PaymentAllocationDTO,
    PaymentDTO,
    RefundDTO,
    StudentAccountDTO,
)
from app.application.finance.handlers import (
    AddBillingAccountMemberHandler,
    AllocatePaymentHandler,
    CancelContractHandler,
    CloseBillingAccountHandler,
    CreateBillingAccountHandler,
    CreateContractHandler,
    CreateRefundHandler,
    GetBillingAccountByIdHandler,
    GetAllocationProposalHandler,
    GetBookSaleByIdHandler,
    GetContractByEnrollmentHandler,
    GetContractByIdHandler,
    GetInvoiceByIdHandler,
    GetRefundByIdHandler,
    IssuePeriodInvoicesHandler,
    ListAllocationsByAccountHandler,
    ListBillingAccountsHandler,
    ListBookSalesHandler,
    ListContractsHandler,
    ListInvoicesByContractHandler,
    ListInvoicesHandler,
    ListPaymentsByInvoiceHandler,
    ListRefundsByContractHandler,
    ListRefundsByInvoiceHandler,
    ListStudentAccountsHandler,
    RecordAccountPaymentHandler,
    RecordBookSaleHandler,
    RecordPaymentHandler,
    RemoveBillingAccountMemberHandler,
    ReverseAllocationHandler,
    _FinanceReferenceValidator,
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
from app.db.session import get_db
from app.domains.finance.identifiers import (
    BillingAccountId,
    BookSaleId,
    FinancialContractId,
    InvoiceId,
    PaymentAllocationId,
    RefundId,
)
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.messaging.outbox_event_publisher import OutboxEventPublisher
from app.infrastructure.persistence.finance.allocation_proposal_read_model import (
    SqlAlchemyAllocationProposalReadModel,
)
from app.infrastructure.persistence.finance.billing_account_repository import (
    SqlAlchemyBillingAccountRepository,
)
from app.infrastructure.persistence.finance.book_sale_catalog_read_model import (
    SqlAlchemyBookSaleCatalogReadModel,
)
from app.infrastructure.persistence.finance.book_sale_repository import (
    SqlAlchemyBookSaleRepository,
)
from app.infrastructure.persistence.finance.financial_contract_repository import (
    SqlAlchemyFinancialContractRepository,
)
from app.infrastructure.persistence.finance.group_package_price_read_model import (
    SqlAlchemyGroupPackagePriceReadModel,
)
from app.infrastructure.persistence.finance.invoice_repository import (
    SqlAlchemyInvoiceRepository,
)
from app.infrastructure.persistence.finance.payment_allocation_repository import (
    SqlAlchemyPaymentAllocationRepository,
)
from app.infrastructure.persistence.finance.payment_repository import (
    SqlAlchemyPaymentRepository,
)
from app.infrastructure.persistence.finance.refund_repository import (
    SqlAlchemyRefundRepository,
)
from app.infrastructure.persistence.finance.student_account_read_model import (
    SqlAlchemyStudentAccountReadModel,
)
from app.infrastructure.persistence.finance.student_reference_probe import (
    SqlAlchemyStudentReferenceProbe,
)
from app.infrastructure.persistence.outbox.outbox_repository import (
    SqlAlchemyOutboxEntryRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.enrollment_repository import EnrollmentRepository
from app.schemas.finance import (
    AllocationProposalLineResponse,
    AllocationProposalResponse,
    BillingAccountCreate,
    BillingAccountMemberAdd,
    BillingAccountResponse,
    BillingPeriodIssueRequest,
    BillingPeriodPreviewResponse,
    BillingPeriodResponse,
    BookSaleCreate,
    BookSaleItemResponse,
    BookSaleResponse,
    ContractCreate,
    ContractResponse,
    InvoiceLineResponse,
    InvoiceResponse,
    PaymentAllocationCreate,
    PaymentAllocationResponse,
    PaymentAllocationReverse,
    PaymentCreate,
    PaymentResponse,
    RefundCreate,
    RefundResponse,
    StudentAccountResponse,
)

router = APIRouter(tags=["Finance"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------


def _to_payment_response(dto: PaymentDTO) -> PaymentResponse:
    return PaymentResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        invoice_id=dto.invoice_id,
        billing_account_id=dto.billing_account_id,
        amount=dto.amount,
        method=dto.method.value,
        reference=dto.reference,
        paid_at=dto.paid_at,
    )


def _to_billing_account_response(
    dto: BillingAccountDTO,
) -> BillingAccountResponse:
    """ADR-049 schema boundary — ``school_id`` mirrors ``tenant_id``.
    ``derived_credit`` is computed and is NOT an AR figure."""
    return BillingAccountResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        currency=dto.currency,
        label=dto.label,
        status=dto.status.value,
        members=list(dto.members),
        derived_credit=dto.derived_credit,
        created_at=dto.created_at,
        closed_at=dto.closed_at,
    )


def _to_allocation_response(
    dto: PaymentAllocationDTO,
) -> PaymentAllocationResponse:
    return PaymentAllocationResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        billing_account_id=dto.billing_account_id,
        invoice_id=dto.invoice_id,
        amount=dto.amount,
        actor_id=dto.actor_id,
        reason=dto.reason,
        created_at=dto.created_at,
        reversal_of_id=dto.reversal_of_id,
    )


def _to_proposal_response(
    dto: AllocationProposalDTO,
) -> AllocationProposalResponse:
    """ADR-050 ``A-7`` — read-only FIFO proposal; nothing was written."""
    return AllocationProposalResponse(
        billing_account_id=dto.billing_account_id,
        available_credit=dto.available_credit,
        remaining_credit=dto.remaining_credit,
        lines=[
            AllocationProposalLineResponse(
                invoice_id=line.invoice_id,
                number=line.number,
                due_date=line.due_date,
                balance=line.balance,
                proposed_amount=line.proposed_amount,
            )
            for line in dto.lines
        ],
    )


def _to_refund_response(dto: RefundDTO) -> RefundResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027
    zero translation); status is the RECORDED token verbatim; no
    version exposed (ADR-028 P4)."""
    return RefundResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        contract_id=dto.contract_id,
        invoice_id=dto.invoice_id,
        payment_id=dto.payment_id,
        amount=dto.amount,
        reason=dto.reason,
        reason_code=dto.reason_code,
        created_by=dto.created_by,
        status=dto.status,
        return_method=dto.return_method,
        external_reference=dto.external_reference,
        created_at=dto.created_at,
    )


def _to_book_sale_response(dto: BookSaleDTO) -> BookSaleResponse:
    return BookSaleResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        student_id=dto.student_id,
        enrollment_id=dto.enrollment_id,
        contract_id=dto.contract_id,
        invoice_id=dto.invoice_id,
        currency=dto.currency,
        total_amount=dto.total_amount,
        sold_at=dto.sold_at,
        sold_by=dto.sold_by,
        created_at=dto.created_at,
        items=[
            BookSaleItemResponse(
                product_entity_id=i.product_entity_id,
                product_version_id=i.product_version_id,
                product_name=i.product_name,
                quantity=i.quantity,
                unit_amount=i.unit_amount,
                line_amount=i.line_amount,
            )
            for i in dto.items
        ],
    )


def _to_invoice_line_response(dto) -> InvoiceLineResponse:
    return InvoiceLineResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        invoice_id=dto.invoice_id,
        line_type=dto.line_type.value,
        description=dto.description,
        amount=dto.amount,
        created_at=dto.created_at,
    )


def _to_invoice_response(dto: InvoiceDTO) -> InvoiceResponse:
    return InvoiceResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        contract_id=dto.contract_id,
        number=dto.number,
        due_date=dto.due_date,
        amount=dto.amount,
        balance=dto.balance,
        status=dto.status.value,
        created_at=dto.created_at,
        payments=[_to_payment_response(p) for p in dto.payments],
        period_start=dto.period_start,
        period_end=dto.period_end,
        lines=[_to_invoice_line_response(line) for line in dto.lines],
    )


def _to_contract_response(dto: ContractDTO) -> ContractResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027
    zero translation); status serializes the enum name-token verbatim;
    no version exposed (ADR-028 P4)."""
    return ContractResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        enrollment_id=dto.enrollment_id,
        currency=dto.currency,
        base_amount=dto.base_amount,
        discount_amount=dto.discount_amount,
        registration_fee=dto.registration_fee,
        status=dto.status.value,
        created_at=dto.created_at,
        invoices=[_to_invoice_response(i) for i in dto.invoices],
        monthly_amount=dto.monthly_amount,
        discount_reason=dto.discount_reason,
        discount_actor_id=dto.discount_actor_id,
        book_fee=dto.book_fee,
        book_package_version_id=dto.book_package_version_id,
    )


def _to_billing_period_response(
    dto: BillingPeriodSummaryDTO,
) -> BillingPeriodResponse:
    """ADR-048 schema boundary — persisted invoices on a fresh run, a
    read-only preview on ``dry_run``."""
    return BillingPeriodResponse(
        period=dto.period,
        period_start=dto.period_start,
        period_end=dto.period_end,
        dry_run=dto.dry_run,
        issued=dto.issued,
        skipped_existing=dto.skipped_existing,
        skipped_not_active=dto.skipped_not_active,
        invoices=[_to_invoice_response(i) for i in dto.invoices],
        preview=[
            BillingPeriodPreviewResponse(
                contract_id=p.contract_id,
                number=p.number,
                amount=p.amount,
                due_date=p.due_date,
                period_start=p.period_start,
                period_end=p.period_end,
            )
            for p in dto.preview
        ],
    )


def _to_student_account_response(
    dto: StudentAccountDTO,
) -> StudentAccountResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027);
    the contract status is the enum name-token verbatim. No derived
    financial status is emitted: that derivation belongs to the client
    (ACT-11 authorization §3)."""
    return StudentAccountResponse(
        contract_id=dto.contract_id,
        school_id=dto.tenant_id,
        enrollment_id=dto.enrollment_id,
        currency=dto.currency,
        contract_status=dto.contract_status,
        total_amount=dto.total_amount,
        paid_amount=dto.paid_amount,
        remaining_amount=dto.remaining_amount,
        invoice_id=dto.invoice_id,
        invoice_balance=dto.invoice_balance,
        created_at=dto.created_at,
    )


def _contract_repo(db: Session, tenant_id: str):
    return SqlAlchemyFinancialContractRepository(db, tenant_id=tenant_id)


def _invoice_repo(db: Session, tenant_id: str):
    return SqlAlchemyInvoiceRepository(db, tenant_id=tenant_id)


def _payment_repo(db: Session, tenant_id: str):
    return SqlAlchemyPaymentRepository(db, tenant_id=tenant_id)


def _refund_repo(db: Session, tenant_id: str):
    return SqlAlchemyRefundRepository(db, tenant_id=tenant_id)


def _book_sale_repo(db: Session, tenant_id: str):
    return SqlAlchemyBookSaleRepository(db, tenant_id=tenant_id)


def _account_repo(db: Session, tenant_id: str):
    return SqlAlchemyBillingAccountRepository(db, tenant_id=tenant_id)


def _allocation_repo(db: Session, tenant_id: str):
    return SqlAlchemyPaymentAllocationRepository(db, tenant_id=tenant_id)


def _current_user_id(current_user: ICurrentUser) -> str | None:
    return current_user.user_id.value if current_user.user_id is not None else None


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (
        (error.message if error is not None else "Operation failed")
        or "Operation failed"
    )
    if code == "NOT_FOUND":
        return HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "CONFLICT":
        return HTTPException(status_code=http_status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
        return HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail=detail)
    if code == "UNPROCESSABLE":
        return HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=detail,
        )
    return HTTPException(
        status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail,
    )


def _run_command(handler, command) -> Any:
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=http_status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _run_query(handler, query):
    result = handler.handle(query)
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe_contract_owned(
    db: Session, contract_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe: cross-tenant access to a contract is
    403, never 404, never data; a missing contract stays 404 (parity)."""
    contract = SqlAlchemyFinancialContractRepository(db).get_by_id(
        FinancialContractId(contract_id)
    )
    if contract is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="FinancialContract not found",
        )
    if contract.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this contract")


def _probe_invoice_owned(
    db: Session, invoice_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe (invoice path)."""
    invoice = SqlAlchemyInvoiceRepository(db).get_by_id(
        InvoiceId(invoice_id)
    )
    if invoice is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )
    if invoice.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this invoice")


def _probe_refund_owned(
    db: Session, refund_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe (refund path, ADR-040 §13/§19)."""
    refund = SqlAlchemyRefundRepository(db).get_by_id(RefundId(refund_id))
    if refund is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Refund not found",
        )
    if refund.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this refund")


def _probe_book_sale_owned(
    db: Session, book_sale_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe (book-sale path, S5)."""
    sale = SqlAlchemyBookSaleRepository(db).get_by_id(
        BookSaleId(book_sale_id)
    )
    if sale is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="BookSale not found",
        )
    if sale.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this book sale")


def _probe_account_owned(
    db: Session, account_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe (billing-account path, ADR-049)."""
    account = SqlAlchemyBillingAccountRepository(db).get_by_id(
        BillingAccountId(account_id)
    )
    if account is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="BillingAccount not found",
        )
    if account.tenant_id != tenant_id:
        raise ForbiddenHTTP(
            "You do not have access to this billing account"
        )


def _probe_allocation_owned(
    db: Session, allocation_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe (allocation path, ADR-050)."""
    allocation = SqlAlchemyPaymentAllocationRepository(db).get_by_id(
        PaymentAllocationId(allocation_id)
    )
    if allocation is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="PaymentAllocation not found",
        )
    if allocation.tenant_id != tenant_id:
        raise ForbiddenHTTP(
            "You do not have access to this payment allocation"
        )


def _default_validator(db: Session) -> _FinanceReferenceValidator:
    return _FinanceReferenceValidator(EnrollmentRepository(db))


# ---------------------------------------------------------------------------
# Endpoints (10; OpenAPI 75 -> 85)
# ---------------------------------------------------------------------------


@router.get(
    "/finance/contracts", response_model=list[ContractResponse]
)
def list_contracts(
    current_user: ICurrentUser = Depends(require_permission("finance.contract_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListContractsHandler(
            _contract_repo(db, tenant_id),
            _invoice_repo(db, tenant_id),
            _payment_repo(db, tenant_id),
        ),
        ListContractsQuery(tenant_id=tenant_id),
    )
    return [_to_contract_response(d) for d in dtos]


@router.post(
    "/finance/contracts",
    response_model=ContractResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def create_contract(
    data: ContractCreate,
    current_user: ICurrentUser = Depends(require_permission("finance.contract_create")),
    _invoice_create: ICurrentUser = Depends(
        require_permission("finance.invoice_create")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Creates the contract (ACTIVE — legacy production truth) and issues
    the invoice pair in one operation. Gated by BOTH ``finance.
    contract_create`` and ``finance.invoice_create`` (the command IS the
    invoice issuance — ADR-035 §10)."""
    if data.discount_amount > 0 and not (data.discount_reason or "").strip():
        # P2 (GC-8, bounded) — a discount is never silent; 422 at the
        # boundary, before any write.
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="discount_reason is required when discount_amount > 0",
        )
    repo_contracts = _contract_repo(db, tenant_id)
    repo_invoices = _invoice_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_contract_response(
        _run_command(
            CreateContractHandler(
                repo_contracts,
                repo_invoices,
                uow,
                publisher,
                DomainEventDispatcher(),
                _default_validator(db),
                SqlAlchemyGroupPackagePriceReadModel(db),
            ),
            CreateContractCommand(
                tenant_id=tenant_id,
                enrollment_id=data.enrollment_id,
                currency=data.currency,
                base_amount=data.base_amount,
                discount_amount=data.discount_amount,
                registration_fee=data.registration_fee,
                due_date=data.due_date,
                monthly_amount=data.monthly_amount,
                discount_reason=data.discount_reason,
                discount_actor_id=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/finance/billing-periods/{period}/invoices",
    response_model=BillingPeriodResponse,
)
def issue_period_invoices(
    period: str = Path(
        ...,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description="Billing period as YYYY-MM (calendar month)",
    ),
    data: BillingPeriodIssueRequest | None = None,
    current_user: ICurrentUser = Depends(
        require_permission("finance.invoice_create")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-048 (GC-1 = B) — issue the month's invoices, idempotently.

    Manual first (Q5), schedulable later without a behaviour change.
    Only contracts with an explicit monthly amount are billed (Q8); an
    enrollment that is not ACTIVE is skipped (Q4); ``dry_run`` previews
    without writing (BQ-6). Gated by the existing
    ``finance.invoice_create`` — no new permission code (ADR-048 §7).
    """
    dto = _run_command(
        IssuePeriodInvoicesHandler(
            _contract_repo(db, tenant_id),
            _invoice_repo(db, tenant_id),
            EnrollmentRepository(db),
            SessionUnitOfWork(db),
            InMemoryEventPublisher(),
            DomainEventDispatcher(),
        ),
        IssuePeriodInvoicesCommand(
            tenant_id=tenant_id,
            period=period,
            dry_run=data.dry_run if data is not None else False,
        ),
    )
    return _to_billing_period_response(dto)


@router.get(
    "/finance/contracts/{contract_id}",
    response_model=ContractResponse,
)
def get_contract(
    contract_id: str,
    current_user: ICurrentUser = Depends(require_permission("finance.contract_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_contract_owned(db, contract_id, tenant_id)
    dto = _run_query(
        GetContractByIdHandler(
            _contract_repo(db, tenant_id),
            _invoice_repo(db, tenant_id),
            _payment_repo(db, tenant_id),
        ),
        GetContractByIdQuery(
            tenant_id=tenant_id, contract_id=contract_id
        ),
    )
    return _to_contract_response(dto)


@router.post(
    "/finance/contracts/{contract_id}/cancel",
    response_model=ContractResponse,
)
def cancel_contract(
    contract_id: str,
    current_user: ICurrentUser = Depends(require_permission("finance.contract_cancel")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ACTIVE -> CANCELLED — TERMINAL (ADR-035 §5). Delete guard
    (ADR-040 §10): a contract with recorded payments can be cancelled
    ONLY when refund records cover all payments per invoice; uncovered
    paid invoices keep the certified 409."""
    repo_contracts = _contract_repo(db, tenant_id)
    repo_invoices = _invoice_repo(db, tenant_id)
    repo_payments = _payment_repo(db, tenant_id)
    repo_refunds = _refund_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_contract_response(
        _run_command(
            CancelContractHandler(
                repo_contracts,
                repo_invoices,
                repo_payments,
                repo_refunds,
                uow,
                publisher,
                DomainEventDispatcher(),
            ),
            CancelContractCommand(
                tenant_id=tenant_id, contract_id=contract_id
            ),
        )
    )


@router.get(
    "/finance/enrollments/{enrollment_id}/contract",
    response_model=ContractResponse,
)
def get_contract_by_enrollment(
    enrollment_id: str,
    current_user: ICurrentUser = Depends(require_permission("finance.contract_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Legacy router parity (GET /billing/enrollments/{id}/contract)."""
    dto = _run_query(
        GetContractByEnrollmentHandler(
            _contract_repo(db, tenant_id),
            _invoice_repo(db, tenant_id),
            _payment_repo(db, tenant_id),
        ),
        GetContractByEnrollmentQuery(
            tenant_id=tenant_id, enrollment_id=enrollment_id
        ),
    )
    return _to_contract_response(dto)


@router.get(
    "/finance/invoices", response_model=list[InvoiceResponse]
)
def list_invoices(
    current_user: ICurrentUser = Depends(require_permission("finance.invoice_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListInvoicesHandler(
            _invoice_repo(db, tenant_id),
            _payment_repo(db, tenant_id),
        ),
        ListInvoicesQuery(tenant_id=tenant_id),
    )
    return [_to_invoice_response(d) for d in dtos]


@router.get(
    "/finance/invoices/{invoice_id}",
    response_model=InvoiceResponse,
)
def get_invoice(
    invoice_id: str,
    current_user: ICurrentUser = Depends(require_permission("finance.invoice_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_invoice_owned(db, invoice_id, tenant_id)
    dto = _run_query(
        GetInvoiceByIdHandler(
            _invoice_repo(db, tenant_id),
            _payment_repo(db, tenant_id),
        ),
        GetInvoiceByIdQuery(
            tenant_id=tenant_id, invoice_id=invoice_id
        ),
    )
    return _to_invoice_response(dto)


@router.get(
    "/finance/contracts/{contract_id}/invoices",
    response_model=list[InvoiceResponse],
)
def list_contract_invoices(
    contract_id: str,
    current_user: ICurrentUser = Depends(require_permission("finance.invoice_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_contract_owned(db, contract_id, tenant_id)
    dtos = _run_query(
        ListInvoicesByContractHandler(
            _invoice_repo(db, tenant_id),
            _payment_repo(db, tenant_id),
        ),
        ListInvoicesByContractQuery(
            tenant_id=tenant_id, contract_id=contract_id
        ),
    )
    return [_to_invoice_response(d) for d in dtos]


@router.post(
    "/finance/invoices/{invoice_id}/payments",
    response_model=PaymentResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def record_payment(
    invoice_id: str,
    data: PaymentCreate,
    current_user: ICurrentUser = Depends(require_permission("finance.payment_record")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Records a payment (legacy router parity). Overpayment is rejected
    (400); balance reaches 0 -> PAID (InvoiceSettled, ADR-035 §7).

    I-002: uses OutboxEventPublisher for reliable cross-BC event
    publication. PaymentRecorded is persisted to the Transactional Outbox
    within the Finance transaction. Cross-BC delivery to the Enrollment
    consumer is handled by OutboxProcessor AFTER Finance COMMIT."""
    repo_invoices = _invoice_repo(db, tenant_id)
    repo_payments = _payment_repo(db, tenant_id)
    repo_contracts = _contract_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    # I-002: OutboxEventPublisher for reliable cross-BC event delivery.
    # PaymentRecorded is written to the outbox within the Finance
    # transaction. No cross-BC consumer invocation here.
    outbox_repo = SqlAlchemyOutboxEntryRepository(db, tenant_id)
    publisher = OutboxEventPublisher(outbox_repo)
    return _to_payment_response(
        _run_command(
            RecordPaymentHandler(
                repo_invoices, repo_payments, uow, publisher,
                DomainEventDispatcher(), repo_contracts,
            ),
            RecordPaymentCommand(
                tenant_id=tenant_id,
                invoice_id=invoice_id,
                amount=data.amount,
                method=data.method,
                reference=data.reference,
            ),
        )
    )


@router.get(
    "/finance/invoices/{invoice_id}/payments",
    response_model=list[PaymentResponse],
)
def list_invoice_payments(
    invoice_id: str,
    current_user: ICurrentUser = Depends(require_permission("finance.payment_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_invoice_owned(db, invoice_id, tenant_id)
    dtos = _run_query(
        ListPaymentsByInvoiceHandler(
            _payment_repo(db, tenant_id),
        ),
        ListPaymentsByInvoiceQuery(
            tenant_id=tenant_id, invoice_id=invoice_id
        ),
    )
    return [_to_payment_response(d) for d in dtos]


@router.get(
    "/finance/student-accounts",
    response_model=list[StudentAccountResponse],
)
def list_student_accounts(
    current_user: ICurrentUser = Depends(require_permission("finance.contract_view")),
    _invoice_view: ICurrentUser = Depends(
        require_permission("finance.invoice_view")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ACT-11 — per-contract money roll-up, aggregated in SQL.

    One row per financial contract, carrying course price, paid and
    remaining. The contract is the account because the obligation belongs
    to the enrollment (F-2); there is no grain above it, so no family or
    sibling total can be asked for here (OD-8).

    Gated by BOTH ``finance.contract_view`` (the contract row) and
    ``finance.invoice_view`` (the invoice-derived figures) — a total this
    endpoint returns is never one the caller could not assemble from rows
    it may already read (ADR-035 §10). Read-only: no unit of work, no
    write, no event; Finance stays single-writer."""
    dtos = _run_query(
        ListStudentAccountsHandler(
            SqlAlchemyStudentAccountReadModel(db),
        ),
        ListStudentAccountsQuery(tenant_id=tenant_id),
    )
    return [_to_student_account_response(d) for d in dtos]


# ---------------------------------------------------------------------------
# BCMP-014 refund endpoints (4; ADR-040 §13 — additive surface)
# ---------------------------------------------------------------------------


@router.post(
    "/finance/refunds",
    response_model=RefundResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def create_refund(
    data: RefundCreate,
    current_user: ICurrentUser = Depends(require_permission("finance.refund_create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Records the refund fact (ADR-040 §13) — invoice-scoped, amount
    <= refundable (RT-1), reason required (RT-3), recording only
    (RT-4). Idempotency-key replay returns the existing record with
    200; a fresh refund answers 201. Refunds are immutable — no
    update/delete surface exists."""
    repo_contracts = _contract_repo(db, tenant_id)
    repo_invoices = _invoice_repo(db, tenant_id)
    repo_payments = _payment_repo(db, tenant_id)
    repo_refunds = _refund_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    result = _run_command(
        CreateRefundHandler(
            repo_contracts,
            repo_invoices,
            repo_payments,
            repo_refunds,
            uow,
            publisher,
            DomainEventDispatcher(),
        ),
        CreateRefundCommand(
            tenant_id=tenant_id,
            invoice_id=data.invoice_id,
            amount=data.amount,
            reason=data.reason,
            reason_code=data.reason_code,
            payment_id=data.payment_id,
            created_by=_current_user_id(current_user),
            idempotency_key=data.idempotency_key,
            return_method=data.return_method,
            external_reference=data.external_reference,
        ),
    )
    response = _to_refund_response(result.dto)
    if result.replayed:
        # ADR-040 §13 — idempotency-key replay: 200 with the existing
        # record (no duplicate row, no duplicate event).
        return JSONResponse(
            status_code=http_status.HTTP_200_OK,
            content=response.model_dump(mode="json"),
        )
    return response


@router.get(
    "/finance/refunds/{refund_id}",
    response_model=RefundResponse,
)
def get_refund(
    refund_id: str,
    current_user: ICurrentUser = Depends(require_permission("finance.refund_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_refund_owned(db, refund_id, tenant_id)
    dto = _run_query(
        GetRefundByIdHandler(
            _refund_repo(db, tenant_id),
        ),
        GetRefundByIdQuery(
            tenant_id=tenant_id, refund_id=refund_id
        ),
    )
    return _to_refund_response(dto)


@router.get(
    "/finance/invoices/{invoice_id}/refunds",
    response_model=list[RefundResponse],
)
def list_invoice_refunds(
    invoice_id: str,
    current_user: ICurrentUser = Depends(require_permission("finance.refund_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_invoice_owned(db, invoice_id, tenant_id)
    dtos = _run_query(
        ListRefundsByInvoiceHandler(
            _refund_repo(db, tenant_id),
        ),
        ListRefundsByInvoiceQuery(
            tenant_id=tenant_id, invoice_id=invoice_id
        ),
    )
    return [_to_refund_response(d) for d in dtos]


@router.get(
    "/finance/contracts/{contract_id}/refunds",
    response_model=list[RefundResponse],
)
def list_contract_refunds(
    contract_id: str,
    current_user: ICurrentUser = Depends(require_permission("finance.refund_view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_contract_owned(db, contract_id, tenant_id)
    dtos = _run_query(
        ListRefundsByContractHandler(
            _refund_repo(db, tenant_id),
        ),
        ListRefundsByContractQuery(
            tenant_id=tenant_id, contract_id=contract_id
        ),
    )
    return [_to_refund_response(d) for d in dtos]


# ---------------------------------------------------------------------------
# S5 (F-DP-04) — book sales
# ---------------------------------------------------------------------------


@router.post(
    "/finance/book-sales",
    response_model=BookSaleResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def record_book_sale(
    data: BookSaleCreate,
    current_user: ICurrentUser = Depends(
        require_permission("finance.book_sale_create")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """S5 — record books sold on the enrollment's existing ACTIVE contract.

    The sale is one financial obligation expressed as a BOOKS-only
    invoice; the unit price is captured from the request, never read from
    the catalogue. A product must be a current version of the enrollment
    group's level (else 422); no ACTIVE contract -> 409."""
    return _to_book_sale_response(
        _run_command(
            RecordBookSaleHandler(
                _contract_repo(db, tenant_id),
                _invoice_repo(db, tenant_id),
                _book_sale_repo(db, tenant_id),
                EnrollmentRepository(db),
                SqlAlchemyBookSaleCatalogReadModel(db),
                SessionUnitOfWork(db),
                InMemoryEventPublisher(),
                DomainEventDispatcher(),
            ),
            RecordBookSaleCommand(
                tenant_id=tenant_id,
                enrollment_id=data.enrollment_id,
                items=tuple(
                    BookSaleItemInput(
                        product_entity_id=i.product_entity_id,
                        quantity=i.quantity,
                        unit_amount=i.unit_amount,
                    )
                    for i in data.items
                ),
                sold_by=_current_user_id(current_user),
            ),
        )
    )


@router.get(
    "/finance/book-sales",
    response_model=list[BookSaleResponse],
)
def list_book_sales(
    enrollment_id: str | None = None,
    current_user: ICurrentUser = Depends(
        require_permission("finance.book_sale_view")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """S5 — tenant-scoped book-sale list (optional enrollment filter)."""
    dtos = _run_query(
        ListBookSalesHandler(_book_sale_repo(db, tenant_id)),
        ListBookSalesQuery(
            tenant_id=tenant_id, enrollment_id=enrollment_id
        ),
    )
    return [_to_book_sale_response(d) for d in dtos]


@router.get(
    "/finance/book-sales/{book_sale_id}",
    response_model=BookSaleResponse,
)
def get_book_sale(
    book_sale_id: str,
    current_user: ICurrentUser = Depends(
        require_permission("finance.book_sale_view")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """S5 — one book sale with its captured lines."""
    _probe_book_sale_owned(db, book_sale_id, tenant_id)
    dto = _run_query(
        GetBookSaleByIdHandler(_book_sale_repo(db, tenant_id)),
        GetBookSaleByIdQuery(
            tenant_id=tenant_id, book_sale_id=book_sale_id
        ),
    )
    return _to_book_sale_response(dto)


# ---------------------------------------------------------------------------
# ADR-049 billing accounts + ADR-050 allocation (E-1…E-9)
# ---------------------------------------------------------------------------


@router.post(
    "/finance/accounts",
    response_model=BillingAccountResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def create_billing_account(
    data: BillingAccountCreate,
    current_user: ICurrentUser = Depends(
        require_permission("finance.billing_account_create")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-049 §3.1 — open a collection account.

    Members are students, each checked same-tenant at the reference
    boundary. The account stores no balance; ``derived_credit`` is zero
    until the first account payment."""
    return _to_billing_account_response(
        _run_command(
            CreateBillingAccountHandler(
                _account_repo(db, tenant_id),
                SqlAlchemyStudentReferenceProbe(db),
                SessionUnitOfWork(db),
                InMemoryEventPublisher(),
                DomainEventDispatcher(),
            ),
            CreateBillingAccountCommand(
                tenant_id=tenant_id,
                label=data.label,
                currency=data.currency,
                member_student_ids=tuple(data.members),
            ),
        )
    )


@router.get(
    "/finance/accounts", response_model=list[BillingAccountResponse]
)
def list_billing_accounts(
    current_user: ICurrentUser = Depends(
        require_permission("finance.billing_account_view")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListBillingAccountsHandler(_account_repo(db, tenant_id)),
        ListBillingAccountsQuery(tenant_id=tenant_id),
    )
    return [_to_billing_account_response(d) for d in dtos]


@router.get(
    "/finance/accounts/{account_id}",
    response_model=BillingAccountResponse,
)
def get_billing_account(
    account_id: str,
    current_user: ICurrentUser = Depends(
        require_permission("finance.billing_account_view")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_account_owned(db, account_id, tenant_id)
    dto = _run_query(
        GetBillingAccountByIdHandler(_account_repo(db, tenant_id)),
        GetBillingAccountByIdQuery(
            tenant_id=tenant_id, billing_account_id=account_id
        ),
    )
    return _to_billing_account_response(dto)


@router.post(
    "/finance/accounts/{account_id}/members",
    response_model=BillingAccountResponse,
)
def add_billing_account_member(
    account_id: str,
    data: BillingAccountMemberAdd,
    current_user: ICurrentUser = Depends(
        require_permission("finance.billing_account_create")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-049 §3.2 — membership is a row; a CLOSED account refuses new
    members (409)."""
    _probe_account_owned(db, account_id, tenant_id)
    return _to_billing_account_response(
        _run_command(
            AddBillingAccountMemberHandler(
                _account_repo(db, tenant_id),
                SqlAlchemyStudentReferenceProbe(db),
                SessionUnitOfWork(db),
            ),
            AddBillingAccountMemberCommand(
                tenant_id=tenant_id,
                billing_account_id=account_id,
                student_id=data.student_id,
            ),
        )
    )


@router.delete(
    "/finance/accounts/{account_id}/members/{student_id}",
    response_model=BillingAccountResponse,
)
def remove_billing_account_member(
    account_id: str,
    student_id: str,
    current_user: ICurrentUser = Depends(
        require_permission("finance.billing_account_create")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-049 §3.2 — removing a member never cancels a past allocation
    (allocations reference the account, not the membership)."""
    _probe_account_owned(db, account_id, tenant_id)
    return _to_billing_account_response(
        _run_command(
            RemoveBillingAccountMemberHandler(
                _account_repo(db, tenant_id),
                SessionUnitOfWork(db),
            ),
            RemoveBillingAccountMemberCommand(
                tenant_id=tenant_id,
                billing_account_id=account_id,
                student_id=student_id,
            ),
        )
    )


@router.post(
    "/finance/accounts/{account_id}/close",
    response_model=BillingAccountResponse,
)
def close_billing_account(
    account_id: str,
    current_user: ICurrentUser = Depends(
        require_permission("finance.billing_account_close")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-049 §5 / ``I-6`` — CLOSED is terminal; refused (409) while the
    derived credit is not zero."""
    _probe_account_owned(db, account_id, tenant_id)
    return _to_billing_account_response(
        _run_command(
            CloseBillingAccountHandler(
                _account_repo(db, tenant_id),
                SessionUnitOfWork(db),
                InMemoryEventPublisher(),
                DomainEventDispatcher(),
            ),
            CloseBillingAccountCommand(
                tenant_id=tenant_id, billing_account_id=account_id
            ),
        )
    )


@router.post(
    "/finance/accounts/{account_id}/payments",
    response_model=PaymentResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def record_account_payment(
    account_id: str,
    data: PaymentCreate,
    current_user: ICurrentUser = Depends(
        require_permission("finance.payment_record")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-049 §3.3 — money enters the account and NO invoice balance
    moves (``I-2``). Emits ``BillingAccountPaymentRecorded`` through the
    outbox; the invoice-bound ``PaymentRecorded`` contract is untouched."""
    _probe_account_owned(db, account_id, tenant_id)
    outbox_repo = SqlAlchemyOutboxEntryRepository(db, tenant_id)
    return _to_payment_response(
        _run_command(
            RecordAccountPaymentHandler(
                _account_repo(db, tenant_id),
                _payment_repo(db, tenant_id),
                SessionUnitOfWork(db),
                OutboxEventPublisher(outbox_repo),
                DomainEventDispatcher(),
            ),
            RecordAccountPaymentCommand(
                tenant_id=tenant_id,
                billing_account_id=account_id,
                amount=data.amount,
                method=data.method,
                reference=data.reference,
            ),
        )
    )


@router.get(
    "/finance/accounts/{account_id}/allocation-proposal",
    response_model=AllocationProposalResponse,
)
def get_allocation_proposal(
    account_id: str,
    current_user: ICurrentUser = Depends(
        require_permission("finance.allocation_view")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-050 ``A-7`` — automatic FIFO proposal (``due_date``), read-only:
    it writes nothing and reserves nothing. Confirmation happens in
    ``POST …/allocations`` (``F-DP-02 = C``)."""
    _probe_account_owned(db, account_id, tenant_id)
    dto = _run_query(
        GetAllocationProposalHandler(
            _account_repo(db, tenant_id),
            SqlAlchemyAllocationProposalReadModel(db),
        ),
        GetAllocationProposalQuery(
            tenant_id=tenant_id, billing_account_id=account_id
        ),
    )
    return _to_proposal_response(dto)


@router.post(
    "/finance/accounts/{account_id}/allocations",
    response_model=PaymentAllocationResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def allocate_payment(
    account_id: str,
    data: PaymentAllocationCreate,
    current_user: ICurrentUser = Depends(
        require_permission("finance.payment_allocate")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-050 — confirmed allocation of account credit onto one invoice.

    All guards (membership, currency, credit, invoice balance, lifecycle)
    run inside the same transaction as the write; the account row lock
    serializes concurrent allocations."""
    _probe_account_owned(db, account_id, tenant_id)
    _probe_invoice_owned(db, data.invoice_id, tenant_id)
    outbox_repo = SqlAlchemyOutboxEntryRepository(db, tenant_id)
    return _to_allocation_response(
        _run_command(
            AllocatePaymentHandler(
                _account_repo(db, tenant_id),
                _allocation_repo(db, tenant_id),
                _invoice_repo(db, tenant_id),
                _contract_repo(db, tenant_id),
                EnrollmentRepository(db),
                SessionUnitOfWork(db),
                OutboxEventPublisher(outbox_repo),
                DomainEventDispatcher(),
            ),
            AllocatePaymentCommand(
                tenant_id=tenant_id,
                billing_account_id=account_id,
                invoice_id=data.invoice_id,
                amount=data.amount,
                actor_id=_current_user_id(current_user) or "system",
                reason=data.reason,
            ),
        )
    )


@router.post(
    "/finance/allocations/{allocation_id}/reverse",
    response_model=PaymentAllocationResponse,
)
def reverse_payment_allocation(
    allocation_id: str,
    data: PaymentAllocationReverse,
    current_user: ICurrentUser = Depends(
        require_permission("finance.payment_allocate")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-050 ``A-5`` — undo an allocation with a NEW audited row; the
    original is never edited and never deleted (409 if already
    reversed)."""
    _probe_allocation_owned(db, allocation_id, tenant_id)
    outbox_repo = SqlAlchemyOutboxEntryRepository(db, tenant_id)
    return _to_allocation_response(
        _run_command(
            ReverseAllocationHandler(
                _allocation_repo(db, tenant_id),
                _invoice_repo(db, tenant_id),
                SessionUnitOfWork(db),
                OutboxEventPublisher(outbox_repo),
                DomainEventDispatcher(),
            ),
            ReverseAllocationCommand(
                tenant_id=tenant_id,
                allocation_id=allocation_id,
                actor_id=_current_user_id(current_user) or "system",
                reason=data.reason,
            ),
        )
    )


@router.get(
    "/finance/accounts/{account_id}/allocations",
    response_model=list[PaymentAllocationResponse],
)
def list_account_allocations(
    account_id: str,
    current_user: ICurrentUser = Depends(
        require_permission("finance.allocation_view")
    ),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_account_owned(db, account_id, tenant_id)
    dtos = _run_query(
        ListAllocationsByAccountHandler(
            _account_repo(db, tenant_id),
            _allocation_repo(db, tenant_id),
        ),
        ListAllocationsByAccountQuery(
            tenant_id=tenant_id, billing_account_id=account_id
        ),
    )
    return [_to_allocation_response(d) for d in dtos]