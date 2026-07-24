from decimal import Decimal

from sqlalchemy.orm import Session

from app.exceptions.billing import (
    ContractAlreadyExistsException,
    ContractNotFoundException,
    InvoiceNotFoundException,
    PaymentAmountException,
)
from app.exceptions.enrollments import EnrollmentNotFoundException
from app.models.billing import (
    ContractStatus,
    FinancialContract,
    Invoice,
    InvoiceStatus,
    Payment,
)
from app.repositories.billing_repository import (
    ContractRepository,
    InvoiceRepository,
    PaymentRepository,
)
from app.repositories.enrollment_repository import EnrollmentRepository
from app.schemas.billing import ContractCreate, PaymentCreate
from app.services.base_service import BaseService


class BillingService(BaseService):
    def __init__(self, db: Session):
        super().__init__(db)
        self.contracts = ContractRepository(db)
        self.invoices = InvoiceRepository(db)
        self.payments = PaymentRepository(db)
        self.enrollments = EnrollmentRepository(db)

    def create_contract(self, school_id: str, data: ContractCreate):
        enrollment = self.enrollments.get_by_id(data.enrollment_id)
        if enrollment is None or enrollment.school_id != school_id:
            raise EnrollmentNotFoundException()
        if self.contracts.get_by_enrollment(enrollment.id):
            raise ContractAlreadyExistsException()
        total = data.base_amount - data.discount_amount + data.registration_fee
        if total < Decimal(0):
            raise PaymentAmountException()
        contract = FinancialContract(
            school_id=school_id,
            enrollment_id=enrollment.id,
            currency=data.currency,
            base_amount=data.base_amount,
            discount_amount=data.discount_amount,
            registration_fee=data.registration_fee,
            status=ContractStatus.ACTIVE,
        )
        with self.uow:
            self.contracts.add(contract)
            invoice = Invoice(
                school_id=school_id,
                contract_id=contract.id,
                number=f"INV-{contract.id[:8].upper()}",
                due_date=data.due_date,
                amount=total,
                balance=total,
            )
            self.invoices.add(invoice)
            self.uow.commit()
        return contract

    def get_contract(self, enrollment_id: str, school_id: str):
        contract = self.contracts.get_by_enrollment(enrollment_id)
        if contract is None or contract.school_id != school_id:
            raise ContractNotFoundException()
        return contract

    def record_payment(self, invoice_id: str, school_id: str, data: PaymentCreate):
        invoice = self.invoices.get_by_id(invoice_id)
        if invoice is None or invoice.school_id != school_id:
            raise InvoiceNotFoundException()
        if data.amount > invoice.balance:
            raise PaymentAmountException()
        payment = Payment(
            school_id=school_id, invoice_id=invoice.id, **data.model_dump()
        )
        with self.uow:
            self.payments.add(payment)
            invoice.balance -= data.amount
            invoice.status = (
                InvoiceStatus.PAID
                if invoice.balance == 0
                else InvoiceStatus.PARTIALLY_PAID
            )
            self.invoices.update(invoice)
            self.uow.commit()
        return payment
