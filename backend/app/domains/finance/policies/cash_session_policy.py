from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(kw_only=True)
class CashSessionPolicy:
    max_session_duration_hours: int = 12
    variance_threshold: float = 500.0
    require_opening_balance: bool = True
    allow_negative_variance: bool = False

    def is_duration_exceeded(self, opened_at: datetime) -> bool:
        return (datetime.now() - opened_at) > timedelta(hours=self.max_session_duration_hours)

    def is_variance_significant(self, variance: float) -> bool:
        return abs(variance) > self.variance_threshold
