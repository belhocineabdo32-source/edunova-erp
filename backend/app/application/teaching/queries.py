from app.application.query import Query


class GetLessonByIdQuery(Query):
    def __init__(self, lesson_id: str) -> None:
        self.lesson_id = lesson_id


class ListLessonsQuery(Query):
    pass


class ListLessonsByGroupQuery(Query):
    def __init__(self, group_id: str) -> None:
        self.group_id = group_id


class ListLessonsByTeacherQuery(Query):
    def __init__(self, teacher_id: str) -> None:
        self.teacher_id = teacher_id


class ListLessonsByStatusQuery(Query):
    def __init__(self, status: str) -> None:
        self.status = status


class ListCompletedLessonsQuery(Query):
    def __init__(self, program_code: str, level_code: str) -> None:
        self.program_code = program_code
        self.level_code = level_code
