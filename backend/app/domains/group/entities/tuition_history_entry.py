from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class TuitionHistoryEntry(Entity[UUID]):
    amount: Decimal = Decimal(0)
    currency: str = "DZD"
    effective_from: datetime | None = None
    changed_at: datetime | None = None
    changed_by: str = ""
