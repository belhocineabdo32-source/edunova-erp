"""S5 (F-DP-04) — reference lookups for recording a book sale.

Read-only: resolves the enrollment's group level and the product version
valid at sale time. Finance never writes the Books or Group tables; the
captured name/version/price are copied onto its own sale lines.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.finance.dtos import BookProductInfoDTO
from app.application.finance.read_models import BookSaleCatalogReadModel
from app.infrastructure.persistence.enrollment.enrollment_table import (
    enrollment_table,
)
from app.infrastructure.persistence.group.group_table import group_table
from app.infrastructure.persistence.program.books_tables import (
    book_products_table,
)


class SqlAlchemyBookSaleCatalogReadModel(BookSaleCatalogReadModel):
    def __init__(self, session: Session) -> None:
        self._session = session

    def group_level(
        self, tenant_id: str, enrollment_id: str
    ) -> str | None:
        stmt = (
            select(group_table.c.level_id)
            .select_from(
                enrollment_table.join(
                    group_table,
                    (group_table.c.id == enrollment_table.c.current_group_id)
                    & (group_table.c.tenant_id == enrollment_table.c.tenant_id),
                )
            )
            .where(enrollment_table.c.id == enrollment_id)
            .where(enrollment_table.c.tenant_id == tenant_id)
            .limit(1)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def resolve_product(
        self, tenant_id: str, product_entity_id: str, as_of: date
    ) -> BookProductInfoDTO | None:
        stmt = (
            select(
                book_products_table.c.id,
                book_products_table.c.entity_id,
                book_products_table.c.name,
                book_products_table.c.level_id,
            )
            .where(book_products_table.c.tenant_id == tenant_id)
            .where(book_products_table.c.entity_id == product_entity_id)
            .where(book_products_table.c.status == "ACTIVE")
            .where(book_products_table.c.effective_from <= as_of)
            .order_by(book_products_table.c.effective_from.desc())
            .limit(1)
        )
        row = self._session.execute(stmt).mappings().first()
        if row is None:
            return None
        return BookProductInfoDTO(
            product_entity_id=row["entity_id"],
            version_id=row["id"],
            name=row["name"],
            level_id=row["level_id"],
        )
