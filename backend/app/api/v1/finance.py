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

Patterns (BCMP-005/006/007 precedent):
  * every endpoint permission-gated (``finance.contract_view/create/
    cancel`` + ``finance.invoice_view/create`` + ``finance.payment_view/
    record`` — ADR-035 §10; NO delete permissions — CANCELLED/PAID are
    terminal)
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

from fastapi import APIRouter, Depends, HTTPException
from fastapi import status as http_status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.finance.commands import (
    CancelContractCommand,
    CreateContractCommand,
    RecordPaymentCommand,
)
from app.application.finance.dtos import (
    ContractDTO,
    InvoiceDTO,
    PaymentDTO,
)
from app.application.finance.handlers import (
    CancelContractHandler,
    CreateContractHandler,
    GetContractByEnrollmentHandler,
    GetContractByIdHandler,
    GetInvoiceByIdHandler,
    ListContractsHandler,
    ListInvoicesByContractHandler,
    ListInvoicesHandler,
    ListPaymentsByInvoiceHandler,
    RecordPaymentHandler,
    _FinanceReferenceValidator,
)
from app.application.finance.queries import (
    GetContractByEnrollmentQuery,
    GetContractByIdQuery,
    GetInvoiceByIdQuery,
    ListContractsQuery,
    ListInvoicesByContractQuery,
    ListInvoicesQuery,
    ListPaymentsByInvoiceQuery,
)
from app.db.session import get_db
from app.domains.finance.identifiers import FinancialContractId, InvoiceId
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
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
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.enrollment_repository import EnrollmentRepository
from app.schemas.finance import (
    ContractCreate,
    ContractResponse,
    InvoiceResponse,
    PaymentCreate,
    PaymentResponse,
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
    )


def _contract_repo(db: Session, tenant_id: str):
    return SqlAlchemyFinancialContractRepository(db, tenant_id=tenant_id)


def _invoice_repo(db: Session, tenant_id: str):
    return SqlAlchemyInvoiceRepository(db, tenant_id=tenant_id)


def _payment_repo(db: Session, tenant_id: str):
    return SqlAlchemyPaymentRepository(db, tenant_id=tenant_id)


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
            ),
        )
    )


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
    """ACTIVE -> CANCELLED — TERMINAL (ADR-035 §5). Delete guard: a
    contract with recorded payments cannot be cancelled (409)."""
    repo_contracts = _contract_repo(db, tenant_id)
    repo_invoices = _invoice_repo(db, tenant_id)
    repo_payments = _payment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_contract_response(
        _run_command(
            CancelContractHandler(
                repo_contracts,
                repo_invoices,
                repo_payments,
                uow,
                publisher,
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
    (400); balance reaches 0 -> PAID (InvoiceSettled, ADR-035 §7)."""
    repo_invoices = _invoice_repo(db, tenant_id)
    repo_payments = _payment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_payment_response(
        _run_command(
            RecordPaymentHandler(
                repo_invoices, repo_payments, uow, publisher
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