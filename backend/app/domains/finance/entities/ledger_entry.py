from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.finance.value_objects.ledger_entry_type import LedgerEntryType
from app.domains.finance.value_objects.money import Money
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class LedgerEntry(Entity[str]):
    entry_type: LedgerEntryType
    amount: Money
    description: str
    reference_id: str | None = None
    reference_type: str | None = None
    recorded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
