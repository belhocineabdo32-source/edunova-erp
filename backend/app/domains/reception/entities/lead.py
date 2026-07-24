from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.domains.reception.value_objects.guardian_name import GuardianName
from app.domains.reception.value_objects.phone_number import PhoneNumber
from app.domains.reception.value_objects.student_age import StudentAge


class LeadStatus:
    NEW = "NEW"
    CONTACTED = "CONTACTED"
    CONVERTED = "CONVERTED"
    CLOSED = "CLOSED"


@dataclass
class Lead:
    id: str
    school_id: str
    first_name: str
    last_name: str
    guardian_name: GuardianName
    phone_number: PhoneNumber
    student_age: StudentAge
    interested_programs: list[str] = field(default_factory=list)
    status: str = LeadStatus.NEW
    notes: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    created_by: str | None = None

    def contact(self) -> None:
        if self.status != LeadStatus.NEW:
            raise ValueError("Only new leads can be contacted")
        self.status = LeadStatus.CONTACTED

    def convert(self) -> None:
        if self.status not in (LeadStatus.NEW, LeadStatus.CONTACTED):
            raise ValueError("Only new or contacted leads can be converted")
        self.status = LeadStatus.CONVERTED

    def close(self) -> None:
        if self.status in (LeadStatus.CONVERTED, LeadStatus.CLOSED):
            raise ValueError("Lead is already converted or closed")
        self.status = LeadStatus.CLOSED
