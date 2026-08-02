from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class Person(Entity[UUID]):
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    phone: str = ""
