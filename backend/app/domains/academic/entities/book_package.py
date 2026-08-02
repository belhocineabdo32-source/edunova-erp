from dataclasses import dataclass
from uuid import UUID

from app.domains.academic.value_objects.book_price import BookPrice
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class BookPackage(Entity[UUID]):
    name: str = ""
    description: str = ""
    price: BookPrice | None = None
