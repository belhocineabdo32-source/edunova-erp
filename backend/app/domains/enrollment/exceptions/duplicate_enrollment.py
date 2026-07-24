class DuplicateEnrollmentError(Exception):
    def __init__(self, student_id: str, academic_year_id: str) -> None:
        self.student_id = student_id
        self.academic_year_id = academic_year_id
        super().__init__(
            f"Student '{student_id}' already enrolled in academic year '{academic_year_id}'"
        )
