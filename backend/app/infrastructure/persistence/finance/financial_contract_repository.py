from __future__ import annotations

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.identifiers import FinancialContractId
from app.domains.finance.repositories import FinancialContractRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.finance.finance_mapper import (
    contract_to_row,
    row_to_contract,
)
from app.infrastructure.persistence.finance.finance_tables import (
    financial_contracts_table,
)


class SqlAlchemyFinancialContractRepository(FinancialContractRepository):
    """Tenant-scoped FinancialContract repository (ADR-035 §9, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused (ADR-028 §9)
    - optimistic locking: UPDATE ... WHERE version = base -> ConflictError
      (P4 — the ``version`` column is additive, ADR-035 §8)
    - commit-free: no commit/rollback here — UoW owns transactions
    - single writer: Finance only writes financial_contracts — the
      legacy ``school_id`` column is written from the aggregate tenant
      (ADR-027 mirror — no drift; BCMP-004 precedent)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(
                financial_contracts_table.c.tenant_id == self._tenant_id
            )
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: FinancialContractId) -> FinancialContract | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(financial_contracts_table).where(
                        financial_contracts_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_contract(row) if row is not None else None

    def exists_by_id(self, id: FinancialContractId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[FinancialContract]:
        rows = (
            self._session.execute(
                select(financial_contracts_table)
                .where(financial_contracts_table.c.tenant_id == tenant_id)
                .order_by(financial_contracts_table.c.created_at.desc())
            )
            .mappings()
            .all()
        )
        return [row_to_contract(r) for r in rows]

    def find_by_enrollment(
        self, tenant_id: str, enrollment_id: str
    ) -> FinancialContract | None:
        row = (
            self._session.execute(
                select(financial_contracts_table)
                .where(financial_contracts_table.c.tenant_id == tenant_id)
                .where(
                    financial_contracts_table.c.enrollment_id == enrollment_id
                )
            )
            .mappings()
            .first()
        )
        return row_to_contract(row) if row is not None else None

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, contract: FinancialContract) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(financial_contracts_table).values(
                **contract_to_row(contract, tenant_id=self._tenant_id)
            )
        )

    def update(self, contract: FinancialContract) -> None:
        """Version-guarded aggregate UPDATE (P4)."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = contract._base_version
        result = self._session.execute(
            self._scoped(
                update(financial_contracts_table)
                .where(financial_contracts_table.c.id == str(contract.id))
                .where(
                    financial_contracts_table.c.version == expected_version
                )
            ).values(
                **contract_to_row(contract, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="FinancialContract",
                detail=(
                    f"FinancialContract {contract.id} was modified by "
                    "another transaction"
                ),
            )
        contract._base_version = contract.version