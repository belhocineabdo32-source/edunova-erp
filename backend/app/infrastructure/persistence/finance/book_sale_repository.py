from __future__ import annotations

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.domains.finance.entities.book_sale import BookSale
from app.domains.finance.identifiers import BookSaleId
from app.domains.finance.repositories import BookSaleRepository
from app.infrastructure.persistence.finance.finance_mapper import (
    book_sale_item_to_row,
    book_sale_to_row,
    row_to_book_sale,
)
from app.infrastructure.persistence.finance.finance_tables import (
    book_sale_items_table,
    book_sales_table,
)


class SqlAlchemyBookSaleRepository(BookSaleRepository):
    """S5 — tenant-scoped, commit-free, add-only book-sale repository.

    Lines are inserted with their sale; reads load both. No update/delete
    path exists (a book sale is an immutable financial fact).
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(book_sales_table.c.tenant_id == self._tenant_id)
        return query

    def _items(self, tenant_id: str, sale_id: str) -> list:
        return (
            self._session.execute(
                select(book_sale_items_table)
                .where(book_sale_items_table.c.tenant_id == tenant_id)
                .where(book_sale_items_table.c.book_sale_id == sale_id)
                .order_by(book_sale_items_table.c.created_at.asc())
            )
            .mappings()
            .all()
        )

    def get_by_id(self, id: BookSaleId) -> BookSale | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(book_sales_table).where(
                        book_sales_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        if row is None:
            return None
        items = self._items(row["tenant_id"], row["id"])
        return row_to_book_sale(row, items)

    def exists_by_id(self, id: BookSaleId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(
        self, tenant_id: str, enrollment_id: str | None = None
    ) -> list[BookSale]:
        query = (
            select(book_sales_table)
            .where(book_sales_table.c.tenant_id == tenant_id)
            .order_by(book_sales_table.c.sold_at.desc())
        )
        if enrollment_id is not None:
            query = query.where(
                book_sales_table.c.enrollment_id == enrollment_id
            )
        rows = self._session.execute(query).mappings().all()
        return [
            row_to_book_sale(
                row, self._items(row["tenant_id"], row["id"])
            )
            for row in rows
        ]

    def list_by_contract(
        self, tenant_id: str, contract_id: str
    ) -> list[BookSale]:
        rows = (
            self._session.execute(
                select(book_sales_table)
                .where(book_sales_table.c.tenant_id == tenant_id)
                .where(book_sales_table.c.contract_id == contract_id)
                .order_by(book_sales_table.c.sold_at.desc())
            )
            .mappings()
            .all()
        )
        return [
            row_to_book_sale(
                row, self._items(row["tenant_id"], row["id"])
            )
            for row in rows
        ]

    def add(self, sale: BookSale) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(book_sales_table).values(
                **book_sale_to_row(sale, tenant_id=self._tenant_id)
            )
        )
        for item in sale.items:
            self._session.execute(
                insert(book_sale_items_table).values(
                    **book_sale_item_to_row(
                        item,
                        tenant_id=self._tenant_id,
                        book_sale_id=str(sale.id),
                    )
                )
            )
