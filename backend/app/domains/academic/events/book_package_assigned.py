from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class BookPackageAssigned(DomainEvent):
    level_id: str
    book_package_id: UUID
    program_id: str
