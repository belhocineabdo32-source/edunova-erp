from dataclasses import dataclass


@dataclass(frozen=True)
class EnrollmentCompleted:
    enrollment_id: str
    enrollment_number: str
