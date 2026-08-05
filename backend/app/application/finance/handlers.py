from __future__ import annotations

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
from app.application.finance.queries import (
    GetContractByEnrollmentQuery,
    GetContractByIdQuery,
    GetInvoiceByIdQuery,
    ListContractsQuery,
    ListInvoicesByContractQuery,
    ListInvoicesQuery,
    ListPaymentsByInvoiceQuery,
)
from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.entities.payment import Payment
from app.domains.finance.exceptions import (
    InvalidFinanceResultError,
    InvalidFinanceStateError,
)
from app.domains.finance.identifiers import (
    FinancialContractId,
    InvoiceId,
)
from app.domains.finance.repositories import (
    FinancialContractRepository,
    InvoiceRepository,
    PaymentRepository,
)
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.shared.result import Failure, Result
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


def _payment_dto(payment: Payment) -> PaymentDTO:
    return PaymentDTO(
        id=str(payment.id),
        tenant_id=payment.tenant_id,
        invoice_id=payment.invoice_id,
        amount=payment.amount,
        method=payment.method,
        reference=payment.reference,
        paid_at=payment.paid_at,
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
        validator: _FinanceReferenceValidator,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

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
        try:
            contract = FinancialContract.create(
                tenant_id=command.tenant_id,
                enrollment_id=command.enrollment_id,
                currency=command.currency,
                base_amount=command.base_amount,
                discount_amount=command.discount_amount,
                registration_fee=command.registration_fee,
            )
            total = (
                command.base_amount
                - command.discount_amount
                + command.registration_fee
            )
            invoice = Invoice.create(
                tenant_id=command.tenant_id,
                contract_id=str(contract.id),
                number=f"INV-{str(contract.id)[:8].upper()}",
                due_date=command.due_date,
                amount=total,
            )
        except (InvalidFinanceResultError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._contracts.add(contract)
        self._invoices.add(invoice)
        self._uow.commit()
        self._event_publisher.publish_many(
            [*contract.pull_events(), *invoice.pull_events()]
        )
        return Result.success(
            _contract_dto(
                contract, invoices=(_invoice_dto(invoice),)
            )
        )


class CancelContractHandler(
    CommandHandler[CancelContractCommand, Result[ContractDTO, Failure]]
):
    """Ratified command (ADR-035 §5) — ACTIVE -> CANCELLED (TERMINAL).

    Delete guard (ADR-035 §9): a contract with recorded payments on any
    of its invoices cannot be cancelled (raw COUNT probe ->
    ConflictError -> 409)."""

    def __init__(
        self,
        contracts: FinancialContractRepository,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._contracts = contracts
        self._invoices = invoices
        self._payments = payments
        self._uow = uow
        self._event_publisher = event_publisher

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
            if payments:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            f"Contract {command.contract_id} has "
                            f"recorded payments on invoice {invoice.id} "
                            "and cannot be cancelled"
                        ),
                    )
                )
        try:
            contract.cancel()
        except InvalidFinanceStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._contracts.update(contract)
        self._uow.commit()
        self._event_publisher.publish_many(contract.pull_events())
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
    InvoiceSettled) post-commit."""

    def __init__(
        self,
        invoices: InvoiceRepository,
        payments: PaymentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._invoices = invoices
        self._payments = payments
        self._uow = uow
        self._event_publisher = event_publisher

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
            invoice.apply_payment(command.amount)
            payment = Payment.create(
                tenant_id=command.tenant_id,
                invoice_id=str(invoice.id),
                amount=command.amount,
                method=method,
                reference=command.reference,
            )
        except (InvalidFinanceResultError, InvalidFinanceStateError) as e:
            return Result.failure(_handle_domain_error(e))
        self._payments.add(payment)
        self._invoices.update(invoice)
        self._uow.commit()
        self._event_publisher.publish_many(
            [*payment.pull_events(), *invoice.pull_events()]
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