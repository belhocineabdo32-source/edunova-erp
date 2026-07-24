from dataclasses import dataclass


@dataclass(frozen=True)
class EnrollmentCancelled:
    enrollment_id: str
    enrollment_number: str
    reason: str = ""
