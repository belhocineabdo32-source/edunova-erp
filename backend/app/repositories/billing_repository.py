from sqlalchemy.orm import Session

from app.models.billing import FinancialContract, Invoice, Payment
from app.repositories.base_repository import BaseRepository


class ContractRepository(BaseRepository[FinancialContract]):
    model = FinancialContract

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_enrollment(self, enrollment_id):
        return self.query.filter(
            FinancialContract.enrollment_id == enrollment_id
        ).first()


class InvoiceRepository(BaseRepository[Invoice]):
    model = Invoice

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_id(self, invoice_id):
        return self.get(invoice_id)


class PaymentRepository(BaseRepository[Payment]):
    model = Payment

    def __init__(self, db: Session) -> None:
        super().__init__(db)
