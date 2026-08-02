from app.application.query import Query
from app.domains.shared.identifier import EnrollmentId


class GetEnrollmentByIdQuery(Query):
    def __init__(self, enrollment_id: EnrollmentId) -> None:
        self.enrollment_id = enrollment_id


class ListEnrollmentsQuery(Query):
    pass


class ListEnrollmentsByStatusQuery(Query):
    def __init__(self, status: str) -> None:
        self.status = status


class ListEnrollmentsByStudentQuery(Query):
    def __init__(self, student_id: str) -> None:
        self.student_id = student_id
