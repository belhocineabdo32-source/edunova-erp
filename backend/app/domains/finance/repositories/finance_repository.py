from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.entities.study_contract import StudyContract


class FinanceRepository(ABC):
    @abstractmethod
    def save_invoice(self, invoice: Invoice) -> None: ...

    @abstractmethod
    def get_invoice(self, invoice_id: str) -> Invoice | None: ...

    @abstractmethod
    def list_invoices_by_student(self, student_id: str) -> list[Invoice]: ...

    @abstractmethod
    def list_invoices_by_group(self, group_id: str) -> list[Invoice]: ...

    @abstractmethod
    def save_contract(self, contract: StudyContract) -> None: ...

    @abstractmethod
    def get_contract(self, contract_id: str) -> StudyContract | None: ...

    @abstractmethod
    def get_contract_by_enrollment(
        self, enrollment_id: str
    ) -> StudyContract | None: ...

    @abstractmethod
    def list_contracts_by_student(self, student_id: str) -> list[StudyContract]: ...
