from datetime import date

from app.application.query import Query

# ACT-09 (S-6): the four lesson list queries carry OPTIONAL calendar-date
# bounds, inclusive at both ends. Both default to None, which preserves the
# previous unfiltered behaviour exactly.


class GetLessonByIdQuery(Query):
    def __init__(self, lesson_id: str) -> None:
        self.lesson_id = lesson_id


class ListLessonsQuery(Query):
    def __init__(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> None:
        self.date_from = date_from
        self.date_to = date_to


class ListLessonsByGroupQuery(Query):
    def __init__(
        self,
        group_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> None:
        self.group_id = group_id
        self.date_from = date_from
        self.date_to = date_to


class ListLessonsByTeacherQuery(Query):
    def __init__(
        self,
        teacher_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> None:
        self.teacher_id = teacher_id
        self.date_from = date_from
        self.date_to = date_to


class ListLessonsByStatusQuery(Query):
    def __init__(
        self,
        status: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> None:
        self.status = status
        self.date_from = date_from
        self.date_to = date_to


class ListCompletedLessonsQuery(Query):
    def __init__(self, program_code: str, level_code: str) -> None:
        self.program_code = program_code
        self.level_code = level_code
