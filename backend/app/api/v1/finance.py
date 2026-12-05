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
    CancelContractCommand,
    CreateContractCommand,
    CreateRefundCommand,
    IssuePeriodInvoicesCommand,
    RecordPaymentCommand,
)
from app.application.finance.dtos import (
    BillingPeriodSummaryDTO,
    ContractDTO,
    InvoiceDTO,
    PaymentDTO,
    RefundDTO,
    StudentAccountDTO,
)
from app.application.finance.handlers import (
    CancelContractHandler,
    CreateContractHandler,
    CreateRefundHandler,
    GetContractByEnrollmentHandler,
    GetContractByIdHandler,
    GetInvoiceByIdHandler,
    GetRefundByIdHandler,
    IssuePeriodInvoicesHandler,
    ListContractsHandler,
    ListInvoicesByContractHandler,
    ListInvoicesHandler,
    ListPaymentsByInvoiceHandler,
    ListRefundsByContractHandler,
    ListRefundsByInvoiceHandler,
    ListStudentAccountsHandler,
    RecordPaymentHandler,
    _FinanceReferenceValidator,
)
from app.application.finance.queries import (
    GetContractByEnrollmentQuery,
    GetContractByIdQuery,
    GetInvoiceByIdQuery,
    GetRefundByIdQuery,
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
    FinancialContractId,
    InvoiceId,
    RefundId,
)
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.messaging.outbox_event_publisher import OutboxEventPublisher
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
from app.infrastructure.persistence.finance.student_account_read_model import (
    SqlAlchemyStudentAccountReadModel,
)
from app.infrastructure.persistence.outbox.outbox_repository import (
    SqlAlchemyOutboxEntryRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.enrollment_repository import EnrollmentRepository
from app.schemas.finance import (
    BillingPeriodIssueRequest,
    BillingPeriodPreviewResponse,
    BillingPeriodResponse,
    ContractCreate,
    ContractResponse,
    InvoiceLineResponse,
    InvoiceResponse,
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
        amount=dto.amount,
        method=dto.method.value,
        reference=dto.reference,
        paid_at=dto.paid_at,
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
        status=dto.status,
        return_method=dto.return_method,
        external_reference=dto.external_reference,
        created_at=dto.created_at,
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