from __future__ import annotations

from dataclasses import replace

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.teaching.commands import (
    AddLessonNoteCommand,
    CancelLessonCommand,
    CompleteLessonCommand,
    CreateLessonCommand,
    PostponeLessonCommand,
    ReplaceTeacherCommand,
    RescheduleLessonCommand,
    StartLessonCommand,
)
from app.application.teaching.dtos import LessonDTO
from app.application.teaching.queries import (
    GetLessonByIdQuery,
    ListCompletedLessonsQuery,
    ListLessonsByGroupQuery,
    ListLessonsByStatusQuery,
    ListLessonsByTeacherQuery,
    ListLessonsQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.result import Failure, Result
from app.domains.teaching.entities.lesson import Lesson
from app.domains.teaching.events import LevelCompleted, LevelMidpoint, UnitCompleted
from app.domains.teaching.exceptions import InvalidLessonStateError
from app.domains.teaching.repositories import LessonRepository

# Teaching integration events (Event Contract v2 — TEACH-002). These are the
# only Teaching events that carry `tenant_id`; the six internal events are
# unchanged at v1. The Lesson aggregate never sees tenant context — it is
# attached here, at the application boundary, from the authenticated tenant
# (ICurrentUser.tenant_id via get_current_tenant).


def _enrich_tenant(
    events: list[DomainEvent], tenant_id: str
) -> list[DomainEvent]:
    """Attach the authenticated tenant to Teaching integration events (v2).

    Application-layer enrichment only: internal events pass through
    unchanged, and no aggregate or domain code is tenant-aware.
    """
    enriched: list[DomainEvent] = []
    for event in events:
        if isinstance(event, UnitCompleted):
            enriched.append(replace(event, tenant_id=tenant_id))
        elif isinstance(event, LevelMidpoint):
            enriched.append(replace(event, tenant_id=tenant_id))
        elif isinstance(event, LevelCompleted):
            enriched.append(replace(event, tenant_id=tenant_id))
        else:
            enriched.append(event)
    return enriched


def _lesson_to_dto(lesson: Lesson) -> LessonDTO:
    return LessonDTO(
        id=lesson.id,
        group_id=lesson.group_id,
        lesson_number=lesson.lesson_number,
        unit_number=lesson.unit_number,
        level_code=lesson.level_code,
        program_code=lesson.program_code,
        teacher_id=lesson.teacher_id,
        teacher_name=lesson.teacher_name,
        date=lesson.date,
        start_time=lesson.start_time,
        end_time=lesson.end_time,
        topic=lesson.topic,
        materials_covered=lesson.materials_covered,
        teacher_notes=lesson.teacher_notes,
        substitute_teacher_id=lesson.substitute_teacher_id,
        substitute_teacher_name=lesson.substitute_teacher_name,
        postponement_reason=lesson.postponement_reason,
        cancellation_reason=lesson.cancellation_reason,
        status=lesson.status,
        version=lesson.version,
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidLessonStateError):
        return Failure(code="INVALID_STATE", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


class CreateLessonHandler(
    CommandHandler[CreateLessonCommand, Result[LessonDTO, Failure]]
):
    def __init__(
        self,
        repository: LessonRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateLessonCommand
    ) -> Result[LessonDTO, Failure]:
        try:
            lesson = Lesson.create(
                group_id=command.group_id,
                lesson_number=command.lesson_number,
                level_code=command.level_code,
                program_code=command.program_code,
                teacher_id=command.teacher_id,
                teacher_name=command.teacher_name,
                unit_number=command.unit_number,
                date=command.date,
                start_time=command.start_time,
                unit_last_lesson_number=command.unit_last_lesson_number,
                level_last_lesson_number=command.level_last_lesson_number,
                lesson_id=command.lesson_id,
            )
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))
        self._repository.add(lesson)
        self._uow.commit()
        self._event_publisher.publish_many(lesson.pull_events())
        return Result.success(_lesson_to_dto(lesson))


class StartLessonHandler(
    CommandHandler[StartLessonCommand, Result[LessonDTO, Failure]]
):
    def __init__(
        self,
        repository: LessonRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: StartLessonCommand
    ) -> Result[LessonDTO, Failure]:
        lesson = self._repository.get_by_id(command.lesson_id)
        if lesson is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Lesson {command.lesson_id} not found",
                )
            )
        try:
            lesson.begin()
        except InvalidLessonStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(lesson)
        self._uow.commit()
        self._event_publisher.publish_many(lesson.pull_events())
        return Result.success(_lesson_to_dto(lesson))


class CompleteLessonHandler(
    CommandHandler[CompleteLessonCommand, Result[LessonDTO, Failure]]
):
    def __init__(
        self,
        repository: LessonRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        tenant_id: str,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._tenant_id = tenant_id

    def handle(
        self, command: CompleteLessonCommand
    ) -> Result[LessonDTO, Failure]:
        lesson = self._repository.get_by_id(command.lesson_id)
        if lesson is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Lesson {command.lesson_id} not found",
                )
            )
        try:
            lesson.complete(
                topic=command.topic,
                materials_covered=command.materials_covered,
                end_time=command.end_time,
                teacher_id=command.teacher_id,
            )
        except (InvalidLessonStateError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(lesson)
        self._uow.commit()
        self._event_publisher.publish_many(
            _enrich_tenant(lesson.pull_events(), self._tenant_id)
        )
        return Result.success(_lesson_to_dto(lesson))


class CancelLessonHandler(
    CommandHandler[CancelLessonCommand, Result[LessonDTO, Failure]]
):
    def __init__(
        self,
        repository: LessonRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CancelLessonCommand
    ) -> Result[LessonDTO, Failure]:
        lesson = self._repository.get_by_id(command.lesson_id)
        if lesson is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Lesson {command.lesson_id} not found",
                )
            )
        try:
            lesson.cancel(reason=command.reason)
        except InvalidLessonStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(lesson)
        self._uow.commit()
        self._event_publisher.publish_many(lesson.pull_events())
        return Result.success(_lesson_to_dto(lesson))


class PostponeLessonHandler(
    CommandHandler[PostponeLessonCommand, Result[LessonDTO, Failure]]
):
    def __init__(
        self,
        repository: LessonRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: PostponeLessonCommand
    ) -> Result[LessonDTO, Failure]:
        lesson = self._repository.get_by_id(command.lesson_id)
        if lesson is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Lesson {command.lesson_id} not found",
                )
            )
        try:
            lesson.postpone(reason=command.reason)
        except InvalidLessonStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(lesson)
        self._uow.commit()
        self._event_publisher.publish_many(lesson.pull_events())
        return Result.success(_lesson_to_dto(lesson))


class RescheduleLessonHandler(
    CommandHandler[RescheduleLessonCommand, Result[LessonDTO, Failure]]
):
    def __init__(
        self,
        repository: LessonRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RescheduleLessonCommand
    ) -> Result[LessonDTO, Failure]:
        lesson = self._repository.get_by_id(command.lesson_id)
        if lesson is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Lesson {command.lesson_id} not found",
                )
            )
        try:
            lesson.reschedule(date=command.date, start_time=command.start_time)
        except InvalidLessonStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(lesson)
        self._uow.commit()
        self._event_publisher.publish_many(lesson.pull_events())
        return Result.success(_lesson_to_dto(lesson))


class ReplaceTeacherHandler(
    CommandHandler[ReplaceTeacherCommand, Result[LessonDTO, Failure]]
):
    def __init__(
        self,
        repository: LessonRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: ReplaceTeacherCommand
    ) -> Result[LessonDTO, Failure]:
        lesson = self._repository.get_by_id(command.lesson_id)
        if lesson is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Lesson {command.lesson_id} not found",
                )
            )
        try:
            lesson.replace_teacher(
                substitute_teacher_id=command.substitute_teacher_id,
                substitute_teacher_name=command.substitute_teacher_name,
            )
        except InvalidLessonStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(lesson)
        self._uow.commit()
        self._event_publisher.publish_many(lesson.pull_events())
        return Result.success(_lesson_to_dto(lesson))


class AddLessonNoteHandler(
    CommandHandler[AddLessonNoteCommand, Result[LessonDTO, Failure]]
):
    def __init__(
        self,
        repository: LessonRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: AddLessonNoteCommand
    ) -> Result[LessonDTO, Failure]:
        lesson = self._repository.get_by_id(command.lesson_id)
        if lesson is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Lesson {command.lesson_id} not found",
                )
            )
        lesson.teacher_notes = command.note
        self._repository.update(lesson)
        self._uow.commit()
        return Result.success(_lesson_to_dto(lesson))


class GetLessonByIdHandler(
    QueryHandler[GetLessonByIdQuery, Result[LessonDTO, Failure]]
):
    def __init__(self, repository: LessonRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetLessonByIdQuery
    ) -> Result[LessonDTO, Failure]:
        lesson = self._repository.get_by_id(query.lesson_id)
        if lesson is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Lesson {query.lesson_id} not found",
                )
            )
        return Result.success(_lesson_to_dto(lesson))


class ListLessonsHandler(
    QueryHandler[ListLessonsQuery, Result[list[LessonDTO], Failure]]
):
    def __init__(self, repository: LessonRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListLessonsQuery
    ) -> Result[list[LessonDTO], Failure]:
        lessons = self._repository.list_all(query.date_from, query.date_to)
        return Result.success([_lesson_to_dto(lesson) for lesson in lessons])


class ListLessonsByGroupHandler(
    QueryHandler[ListLessonsByGroupQuery, Result[list[LessonDTO], Failure]]
):
    def __init__(self, repository: LessonRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListLessonsByGroupQuery
    ) -> Result[list[LessonDTO], Failure]:
        lessons = self._repository.list_by_group(
            query.group_id, query.date_from, query.date_to
        )
        return Result.success([_lesson_to_dto(lesson) for lesson in lessons])


class ListLessonsByTeacherHandler(
    QueryHandler[ListLessonsByTeacherQuery, Result[list[LessonDTO], Failure]]
):
    def __init__(self, repository: LessonRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListLessonsByTeacherQuery
    ) -> Result[list[LessonDTO], Failure]:
        lessons = self._repository.list_by_teacher(
            query.teacher_id, query.date_from, query.date_to
        )
        return Result.success([_lesson_to_dto(lesson) for lesson in lessons])


class ListLessonsByStatusHandler(
    QueryHandler[ListLessonsByStatusQuery, Result[list[LessonDTO], Failure]]
):
    def __init__(self, repository: LessonRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListLessonsByStatusQuery
    ) -> Result[list[LessonDTO], Failure]:
        lessons = self._repository.list_by_status(
            query.status, query.date_from, query.date_to
        )
        return Result.success([_lesson_to_dto(lesson) for lesson in lessons])


class ListCompletedLessonsHandler(
    QueryHandler[ListCompletedLessonsQuery, Result[int, Failure]]
):
    def __init__(self, repository: LessonRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListCompletedLessonsQuery
    ) -> Result[int, Failure]:
        count = self._repository.count_completed_in_level(
            program_code=query.program_code,
            level_code=query.level_code,
        )
        return Result.success(count)
