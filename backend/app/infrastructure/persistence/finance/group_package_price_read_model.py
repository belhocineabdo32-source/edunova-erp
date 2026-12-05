"""S4 (F-DP-03) — resolve the book-package price assigned to an enrollment.

Read-only by construction: this module contains no ``insert``, ``update``
or ``delete`` and opens no unit of work. Finance reads the group's package
assignment and the package version's price, then captures both onto its
own contract row; it never writes the Books or Group tables.

The group carries the logical package (``book_packages.entity_id``); the
price lives on the version effective at contracting time. The CURRENT
version is the price source: a version with no price
(configuration-only) means no book fee — the previous version's price is
never charged silently.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.finance.dtos import GroupPackagePriceDTO
from app.application.finance.read_models import GroupPackagePriceReadModel
from app.infrastructure.persistence.enrollment.enrollment_table import (
    enrollment_table,
)
from app.infrastructure.persistence.group.group_table import group_table
from app.infrastructure.persistence.program.books_tables import (
    book_packages_table,
)


def _money(value: object) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


class SqlAlchemyGroupPackagePriceReadModel(GroupPackagePriceReadModel):
    def __init__(self, session: Session) -> None:
        self._session = session

    def resolve(
        self, tenant_id: str, enrollment_id: str, as_of: date
    ) -> GroupPackagePriceDTO | None:
        stmt = (
            select(
                group_table.c.book_package_id,
                book_packages_table.c.id.label("version_id"),
                book_packages_table.c.price_amount,
                book_packages_table.c.currency,
            )
            .select_from(
                enrollment_table.join(
                    group_table,
                    (group_table.c.id == enrollment_table.c.current_group_id)
                    & (group_table.c.tenant_id == enrollment_table.c.tenant_id),
                ).join(
                    book_packages_table,
                    (book_packages_table.c.entity_id
                     == group_table.c.book_package_id)
                    & (book_packages_table.c.tenant_id
                       == group_table.c.tenant_id),
                )
            )
            .where(enrollment_table.c.id == enrollment_id)
            .where(enrollment_table.c.tenant_id == tenant_id)
            .where(group_table.c.book_package_id.is_not(None))
            .where(book_packages_table.c.status == "ACTIVE")
            .where(book_packages_table.c.effective_from <= as_of)
            .order_by(book_packages_table.c.effective_from.desc())
            .limit(1)
        )
        row = self._session.execute(stmt).mappings().first()
        if row is None or row["price_amount"] is None:
            # The CURRENT version is the price source (F-DP-03 §3/4): a
            # version without a price means "no fee", never "charge the
            # previous version's price".
            return None
        return GroupPackagePriceDTO(
            package_entity_id=row["book_package_id"],
            version_id=row["version_id"],
            amount=_money(row["price_amount"]),
            currency=row["currency"],
        )
