from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.finance.dtos import AllocationCandidateDTO
from app.application.finance.read_models import AllocationProposalReadModel
from app.models.billing import (
    ContractStatus as ContractStatusModel,
)
from app.models.billing import (
    FinancialContract,
    Invoice,
    InvoiceStatus as InvoiceStatusModel,
)
from app.models.enrollment import Enrollment


class SqlAlchemyAllocationProposalReadModel(AllocationProposalReadModel):
    """FIFO candidate query (ADR-050 ``A-7`` / ``F2-Q3``).

    Read-only: a single SELECT over Finance rows joined to the
    reference-only enrollment identity (ADR-035 §6 precedent). Only
    PENDING / PARTIALLY_PAID invoices of member students are returned;
    the invoice's contract must not be CANCELLED and must carry the
    account's currency (ADR-049 ``I-4``).
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_candidates(
        self,
        tenant_id: str,
        student_ids: list[str],
        currency: str,
    ) -> list[AllocationCandidateDTO]:
        if not student_ids:
            return []
        rows = self._session.execute(
            select(
                Invoice.id,
                Invoice.number,
                Invoice.due_date,
                Invoice.balance,
            )
            .join(
                FinancialContract,
                Invoice.contract_id == FinancialContract.id,
            )
            .join(
                Enrollment,
                FinancialContract.enrollment_id == Enrollment.id,
            )
            .where(Invoice.tenant_id == tenant_id)
            .where(FinancialContract.tenant_id == tenant_id)
            .where(Enrollment.tenant_id == tenant_id)
            .where(Enrollment.student_id.in_(student_ids))
            .where(
                Invoice.status.in_(
                    [
                        InvoiceStatusModel.PENDING,
                        InvoiceStatusModel.PARTIALLY_PAID,
                    ]
                )
            )
            .where(FinancialContract.status != ContractStatusModel.CANCELLED)
            .where(FinancialContract.currency == currency)
            .where(Invoice.balance > 0)
            .order_by(Invoice.due_date.asc(), Invoice.number.asc())
        ).all()
        return [
            AllocationCandidateDTO(
                invoice_id=row[0],
                number=row[1],
                due_date=row[2],
                balance=row[3],
            )
            for row in rows
        ]
