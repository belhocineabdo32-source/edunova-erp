from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.domains.academic.value_objects.book_price import BookPrice


@dataclass
class BookPackage:
    id: UUID = field(default_factory=uuid4)
    name: str = ""
    description: str = ""
    price: BookPrice | None = None
