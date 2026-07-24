from dataclasses import dataclass


@dataclass(frozen=True)
class EnrollmentCreated:
    enrollment_id: str
    enrollment_number: str
    student_id: str
    program_id: str
    level_id: str
    academic_year_id: str
