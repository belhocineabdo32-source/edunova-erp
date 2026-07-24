from __future__ import annotations

from dataclasses import dataclass

from app.domains.academic.value_objects.book_price import BookPrice


@dataclass
class BookPackage:
    id: str
    level_id: str
    book_title: str
    author: str | None = None
    isbn: str | None = None
    price: BookPrice | None = None
    is_required: bool = True
    description: str | None = None
