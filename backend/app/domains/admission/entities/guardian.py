from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class Guardian(Entity[UUID]):
    full_name: str = ""
    relationship: str = ""
    phone: str = ""
    email: str = ""
