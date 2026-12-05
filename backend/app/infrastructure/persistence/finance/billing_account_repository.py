from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from app.domains.finance.entities.billing_account import BillingAccount
from app.domains.finance.identifiers import BillingAccountId
from app.domains.finance.repositories import BillingAccountRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.finance.finance_mapper import (
    billing_account_to_row,
    row_to_billing_account,
)
from app.infrastructure.persistence.finance.finance_tables import (
    billing_account_members_table,
    billing_accounts_table,
    payment_allocations_table,
    payments_table,
)


class SqlAlchemyBillingAccountRepository(BillingAccountRepository):
    """Tenant-scoped billing-account repository (ADR-049 §3) — certified
    finance repository contract: ``_scoped`` reads, unscoped writes
    refused, version-guarded UPDATE -> ConflictError, commit-free (UoW
    owns transactions), single writer (Finance owns the account tables)."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(
                billing_accounts_table.c.tenant_id == self._tenant_id
            )
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: BillingAccountId) -> BillingAccount | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(billing_accounts_table).where(
                        billing_accounts_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_billing_account(row) if row is not None else None

    def exists_by_id(self, id: BillingAccountId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[BillingAccount]:
        rows = (
            self._session.execute(
                select(billing_accounts_table)
                .where(billing_accounts_table.c.tenant_id == tenant_id)
                .order_by(billing_accounts_table.c.created_at)
            )
            .mappings()
            .all()
        )
        return [row_to_billing_account(row) for row in rows]

    def list_members(
        self, tenant_id: str, billing_account_id: str
    ) -> list[str]:
        rows = self._session.execute(
            select(billing_account_members_table.c.student_id)
            .where(billing_account_members_table.c.tenant_id == tenant_id)
            .where(
                billing_account_members_table.c.billing_account_id
                == billing_account_id
            )
            .order_by(billing_account_members_table.c.created_at)
        ).all()
        return [row[0] for row in rows]

    def has_member(
        self, tenant_id: str, billing_account_id: str, student_id: str
    ) -> bool:
        row = self._session.execute(
            select(billing_account_members_table.c.id)
            .where(billing_account_members_table.c.tenant_id == tenant_id)
            .where(
                billing_account_members_table.c.billing_account_id
                == billing_account_id
            )
            .where(billing_account_members_table.c.student_id == student_id)
        ).first()
        return row is not None

    def derived_credit(
        self, tenant_id: str, billing_account_id: str
    ) -> Decimal:
        """ADR-049 §3.4 / ADR-050 §3.3 — computed, never stored.

        Account refunds are out of scope (ADR-049 §3.5), so the refund
        term is absent rather than silently invented.
        """
        payments_total = self._session.execute(
            select(func.coalesce(func.sum(payments_table.c.amount), 0))
            .where(payments_table.c.tenant_id == tenant_id)
            .where(
                payments_table.c.billing_account_id == billing_account_id
            )
        ).scalar_one()
        applied = self._session.execute(
            select(func.coalesce(func.sum(payment_allocations_table.c.amount), 0))
            .where(payment_allocations_table.c.tenant_id == tenant_id)
            .where(
                payment_allocations_table.c.billing_account_id
                == billing_account_id
            )
            .where(payment_allocations_table.c.reversal_of_id.is_(None))
        ).scalar_one()
        reversed_back = self._session.execute(
            select(func.coalesce(func.sum(payment_allocations_table.c.amount), 0))
            .where(payment_allocations_table.c.tenant_id == tenant_id)
            .where(
                payment_allocations_table.c.billing_account_id
                == billing_account_id
            )
            .where(payment_allocations_table.c.reversal_of_id.is_not(None))
        ).scalar_one()
        return (
            Decimal(str(payments_total))
            - Decimal(str(applied))
            + Decimal(str(reversed_back))
        )

    # ---- writes ----------------------------------------------------------

    def add(self, account: BillingAccount) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(billing_accounts_table).values(
                **billing_account_to_row(account, tenant_id=self._tenant_id)
            )
        )

    def update(self, account: BillingAccount) -> None:
        """Version-guarded UPDATE (ConcurrencyToken P4) — close only."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = account._base_version
        result = self._session.execute(
            self._scoped(
                update(billing_accounts_table)
                .where(billing_accounts_table.c.id == str(account.id))
                .where(billing_accounts_table.c.version == expected_version)
            ).values(
                **billing_account_to_row(account, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="BillingAccount",
                detail=(
                    f"BillingAccount {account.id} was modified by another "
                    "transaction"
                ),
            )
        account._base_version = account.version

    def add_member(
        self, tenant_id: str, billing_account_id: str, student_id: str
    ) -> None:
        self._session.execute(
            insert(billing_account_members_table).values(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                billing_account_id=billing_account_id,
                student_id=student_id,
                created_at=datetime.now(UTC),
            )
        )

    def remove_member(
        self, tenant_id: str, billing_account_id: str, student_id: str
    ) -> bool:
        result = self._session.execute(
            delete(billing_account_members_table)
            .where(billing_account_members_table.c.tenant_id == tenant_id)
            .where(
                billing_account_members_table.c.billing_account_id
                == billing_account_id
            )
            .where(billing_account_members_table.c.student_id == student_id)
        )
        return result.rowcount > 0  # type: ignore[attr-defined]

    def lock(self, billing_account_id: str) -> None:
        """Serialize concurrent allocations of one account.

        ``with_for_update`` is emitted on PostgreSQL; the SQLite dialect
        compiles it away (tests run single-writer). The read is scoped to
        the account row only — no balance is read or written here.
        """
        self._session.execute(
            select(billing_accounts_table.c.id)
            .where(billing_accounts_table.c.id == billing_account_id)
            .with_for_update()
        )
