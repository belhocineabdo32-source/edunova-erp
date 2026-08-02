from dataclasses import dataclass


@dataclass(frozen=True)
class EnrollmentDTO:
    id: str
    student_id: str
    group_id: str
    level_code: str
    level_name: str
    status: str
    version: int
