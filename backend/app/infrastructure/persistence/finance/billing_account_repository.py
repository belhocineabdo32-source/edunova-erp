from __future__ import annotations

from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.finance.repositories.billing_account_repository import (
    BillingAccountRepository,
)
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.finance.billing_account_mapper import (
    billing_account_to_row,
    credit_transfer_to_row,
    ledger_entry_to_row,
    payment_request_to_row,
    payment_to_row,
    refund_to_row,
    row_to_billing_account,
    row_to_credit_transfer,
    row_to_ledger_entry,
    row_to_payment,
    row_to_payment_request,
    row_to_refund,
)
from app.infrastructure.persistence.finance.tables import (
    billing_account_table,
    credit_transfer_table,
    ledger_entry_table,
    payment_request_table,
    payment_table,
    refund_table,
)


class SqlAlchemyBillingAccountRepository(BillingAccountRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, account: BillingAccount) -> None:
        self._session.execute(
            insert(billing_account_table).values(**billing_account_to_row(account))
        )
        self._save_children(account)

    def _save_children(self, account: BillingAccount) -> None:
        for pr in account.payment_requests.values():
            self._session.execute(
                insert(payment_request_table).values(**payment_request_to_row(pr, account.id))
            )
        for p in account.payments.values():
            self._session.execute(
                insert(payment_table).values(**payment_to_row(p, account.id))
            )
        refund_pr_map: dict[str, str] = {}
        for pr in account.payment_requests.values():
            for ref_id in [r.id for r in account.refunds.values()]:
                if ref_id not in refund_pr_map:
                    refund_pr_map[ref_id] = pr.payment_request_id
        for r in account.refunds.values():
            pr_id = refund_pr_map.get(r.id, "")
            self._session.execute(
                insert(refund_table).values(**refund_to_row(r, account.id, pr_id))
            )
        for ct in account.credit_transfers.values():
            self._session.execute(
                insert(credit_transfer_table).values(**credit_transfer_to_row(ct, account.id))
            )
        for entry in account.ledger_entries:
            self._session.execute(
                insert(ledger_entry_table).values(**ledger_entry_to_row(entry, account.id))
            )

    def get(self, object_id: str) -> BillingAccount | None:
        return self.get_by_id(object_id)

    def get_by_id(self, account_id: str) -> BillingAccount | None:
        row = (
            self._session.execute(
                select(billing_account_table).where(billing_account_table.c.id == account_id)
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return self._load_full_aggregate(row)

    def exists_by_id(self, id: str) -> bool:
        result = self._session.execute(
            select(billing_account_table.c.id).where(billing_account_table.c.id == id)
        ).first()
        return result is not None

    def get_by_student(self, student_id: str) -> BillingAccount | None:
        row = (
            self._session.execute(
                select(billing_account_table).where(
                    billing_account_table.c.student_id == student_id
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return self._load_full_aggregate(row)

    def _load_full_aggregate(self, row: RowMapping) -> BillingAccount:
        account = row_to_billing_account(row)

        pr_rows = (
            self._session.execute(
                select(payment_request_table).where(
                    payment_request_table.c.billing_account_id == row["id"]
                )
            )
            .mappings()
            .all()
        )
        for pr_row in pr_rows:
            pr = row_to_payment_request(pr_row)
            account.payment_requests[pr.payment_request_id] = pr

        payment_rows = (
            self._session.execute(
                select(payment_table).where(
                    payment_table.c.billing_account_id == row["id"]
                )
            )
            .mappings()
            .all()
        )
        for p_row in payment_rows:
            p = row_to_payment(p_row)
            account.payments[p.id] = p

        refund_rows = (
            self._session.execute(
                select(refund_table).where(
                    refund_table.c.billing_account_id == row["id"]
                )
            )
            .mappings()
            .all()
        )
        for r_row in refund_rows:
            r = row_to_refund(r_row)
            account.refunds[r.id] = r

        ct_rows = (
            self._session.execute(
                select(credit_transfer_table).where(
                    credit_transfer_table.c.billing_account_id == row["id"]
                )
            )
            .mappings()
            .all()
        )
        for ct_row in ct_rows:
            ct = row_to_credit_transfer(ct_row)
            account.credit_transfers[ct.id] = ct

        entry_rows = (
            self._session.execute(
                select(ledger_entry_table).where(
                    ledger_entry_table.c.billing_account_id == row["id"]
                )
            )
            .mappings()
            .all()
        )
        for e_row in entry_rows:
            entry = row_to_ledger_entry(e_row)
            account.ledger_entries.append(entry)

        return account

    def update(self, account: BillingAccount) -> None:
        expected_version = account._base_token.version
        result = self._session.execute(
            update(billing_account_table)
            .where(billing_account_table.c.id == account.id)
            .where(billing_account_table.c.version == expected_version)
            .values(**billing_account_to_row(account))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="BillingAccount",
                detail=f"BillingAccount {account.id} was modified by another transaction",
            )

        self._session.execute(
            delete(payment_request_table).where(
                payment_request_table.c.billing_account_id == account.id
            )
        )
        self._session.execute(
            delete(payment_table).where(
                payment_table.c.billing_account_id == account.id
            )
        )
        self._session.execute(
            delete(refund_table).where(
                refund_table.c.billing_account_id == account.id
            )
        )
        self._session.execute(
            delete(credit_transfer_table).where(
                credit_transfer_table.c.billing_account_id == account.id
            )
        )
        self._session.execute(
            delete(ledger_entry_table).where(
                ledger_entry_table.c.billing_account_id == account.id
            )
        )
        self._save_children(account)

    def remove(self, account: BillingAccount) -> None:
        self._session.execute(
            delete(ledger_entry_table).where(
                ledger_entry_table.c.billing_account_id == account.id
            )
        )
        self._session.execute(
            delete(credit_transfer_table).where(
                credit_transfer_table.c.billing_account_id == account.id
            )
        )
        self._session.execute(
            delete(refund_table).where(
                refund_table.c.billing_account_id == account.id
            )
        )
        self._session.execute(
            delete(payment_table).where(
                payment_table.c.billing_account_id == account.id
            )
        )
        self._session.execute(
            delete(payment_request_table).where(
                payment_request_table.c.billing_account_id == account.id
            )
        )
        self._session.execute(
            delete(billing_account_table).where(billing_account_table.c.id == account.id)
        )

    def exists(self, **filters: object) -> bool:
        query = select(billing_account_table.c.id)
        for key, value in filters.items():
            column = getattr(billing_account_table.c, key, None)
            if column is not None:
                query = query.where(column == value)
            else:
                msg = f"Unknown filter column: {key}"
                raise ValueError(msg)
        result = self._session.execute(query).first()
        return result is not None
