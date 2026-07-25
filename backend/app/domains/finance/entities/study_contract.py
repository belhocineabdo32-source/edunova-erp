from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone


@dataclass
class StudyContract:
    contract_id: str
    student_id: str
    guardian_id: str
    group_id: str
    enrollment_id: str
    monthly_fee_amount: float
    currency: str = "DZD"
    is_signed: bool = False
    signed_at: datetime | None = None
    is_active: bool = True
    terminated_at: date | None = None
    termination_reason: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def sign(self) -> None:
        if self.is_signed:
            raise ValueError("Contract is already signed")
        self.is_signed = True
        self.signed_at = datetime.now(timezone.utc)

    def terminate(self, reason: str) -> None:
        if not self.is_active:
            raise ValueError("Contract is already terminated")
        self.is_active = False
        self.terminated_at = datetime.now(timezone.utc).date()
        self.termination_reason = reason
