from __future__ import annotations

from dataclasses import dataclass

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class BookPackageAssigned(DomainEvent):
    level_code: str
    book_package_id: str
    book_price: Money
