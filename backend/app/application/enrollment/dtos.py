from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class EnrollmentDTO:
    id: str
    student_id: str
    subject_id: str
    program_id: str
    level_id: str
    tenant_id: str
    group_id: str | None
    level_code: str
    level_name: str
    status: str
    version: int
    # RATIFIED identifier system — ENR-YYYY-NNNNNN (additive).
    enrollment_number: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
