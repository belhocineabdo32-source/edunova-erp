from app.application.query import Query


class GetAttendanceByIdQuery(Query):
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id


class ListAttendanceSessionsQuery(Query):
    pass


class ListAttendanceByGroupQuery(Query):
    def __init__(self, group_id: str) -> None:
        self.group_id = group_id


class ListAttendanceByLessonQuery(Query):
    def __init__(self, lesson_id: str) -> None:
        self.lesson_id = lesson_id


class ListAttendanceByStatusQuery(Query):
    def __init__(self, status: str) -> None:
        self.status = status


class ListStudentAttendanceHistoryQuery(Query):
    def __init__(self, student_id: str) -> None:
        self.student_id = student_id
