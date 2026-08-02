from __future__ import annotations

from decimal import Decimal

from app.application.assessment.commands import (
    AddNoteCommand,
    CompleteAssessmentCommand,
    CreateAssessmentCommand,
    PublishAssessmentCommand,
    RecordResultCommand,
    ReopenAssessmentCommand,
    RescheduleAssessmentCommand,
    StartAssessmentCommand,
)
from app.application.assessment.dtos import (
    AssessmentDTO,
    AssessmentResultDTO,
    NoteDTO,
    SkillResultDTO,
)
from app.application.assessment.queries import (
    GetAssessmentByIdQuery,
    ListAssessmentsByGroupQuery,
    ListAssessmentsByStatusQuery,
    ListAssessmentsByStudentQuery,
    ListAssessmentsByTypeQuery,
    ListAssessmentsQuery,
)
from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.entities.assessment_note import AssessmentNote
from app.domains.assessment.entities.assessment_result import AssessmentResult
from app.domains.assessment.exceptions import (
    InvalidAssessmentResultError,
    InvalidAssessmentStateError,
)
from app.domains.assessment.repositories import AssessmentRepository
from app.domains.assessment.value_objects.grade import Grade
from app.domains.shared.result import Failure, Result


def _result_to_dto(result: AssessmentResult) -> AssessmentResultDTO:
    return AssessmentResultDTO(
        student_id=result.student_id,
        overall_score=result.overall_score,
        overall_grade=result.overall_grade.value if result.overall_grade else None,
        pass_fail=result.pass_fail.value if result.pass_fail else None,
        teacher_recommendation=result.teacher_recommendation,
        teacher_comments=result.teacher_comments,
        recorded_by=result.recorded_by,
        recorded_at=result.recorded_at,
        skill_results=tuple(
            SkillResultDTO(
                skill=sr.skill,
                score=sr.score,
                grade=sr.grade.value if sr.grade else None,
                pass_fail=sr.pass_fail.value if sr.pass_fail else None,
                comments=sr.comments,
            )
            for sr in result.skill_results
        ),
    )


def _note_to_dto(note: AssessmentNote) -> NoteDTO:
    return NoteDTO(
        id=str(note.id),
        author=note.author,
        content=note.content,
        category=note.category,
    )


def _assessment_to_dto(assessment: Assessment) -> AssessmentDTO:
    return AssessmentDTO(
        id=assessment.id,
        assessment_type=assessment.assessment_type,
        program_id=assessment.program_id,
        level_id=assessment.level_id,
        group_id=assessment.group_id,
        unit_number=assessment.unit_number,
        status=assessment.status,
        scheduled_date=assessment.scheduled_date,
        completed_date=assessment.completed_date,
        published_date=assessment.published_date,
        version=assessment.version,
        results=tuple(_result_to_dto(r) for r in assessment.results),
        notes=tuple(_note_to_dto(n) for n in assessment.notes),
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidAssessmentStateError):
        return Failure(code="INVALID_STATE", message=str(e))
    if isinstance(e, InvalidAssessmentResultError):
        return Failure(code="INVALID_RESULT", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


class CreateAssessmentHandler(
    CommandHandler[CreateAssessmentCommand, Result[AssessmentDTO, Failure]]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateAssessmentCommand
    ) -> Result[AssessmentDTO, Failure]:
        try:
            assessment = Assessment.create(
                assessment_type=command.assessment_type,
                program_id=command.program_id,
                level_id=command.level_id,
                student_ids=command.student_ids,
                group_id=command.group_id,
                unit_number=command.unit_number,
                scheduled_date=command.scheduled_date,
                assessment_id=command.assessment_id,
            )
        except InvalidAssessmentResultError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.add(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(_assessment_to_dto(assessment))


class StartAssessmentHandler(
    CommandHandler[StartAssessmentCommand, Result[AssessmentDTO, Failure]]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: StartAssessmentCommand
    ) -> Result[AssessmentDTO, Failure]:
        assessment = self._repository.get_by_id(command.assessment_id)
        if assessment is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Assessment {command.assessment_id} not found",
                )
            )
        try:
            assessment.start(started_by=command.started_by)
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(_assessment_to_dto(assessment))


class RecordResultHandler(
    CommandHandler[RecordResultCommand, Result[AssessmentDTO, Failure]]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RecordResultCommand
    ) -> Result[AssessmentDTO, Failure]:
        assessment = self._repository.get_by_id(command.assessment_id)
        if assessment is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Assessment {command.assessment_id} not found",
                )
            )
        try:
            grade = Grade(value=command.grade) if command.grade else Grade.c()
            skill_scores = None
            if command.skill_scores:
                skill_scores = [
                    (
                        s["skill"],
                        Decimal(str(s["score"])),
                        Grade(value=s["grade"]) if s.get("grade") else Grade.c(),
                        s.get("comments"),
                    )
                    for s in command.skill_scores
                ]
            assessment.record_result(
                student_id=command.student_id,
                score=command.score,
                grade=grade,
                recorded_by=command.recorded_by,
                teacher_comments=command.teacher_comments,
                teacher_recommendation=command.teacher_recommendation,
                skill_scores=skill_scores,
            )
        except (InvalidAssessmentStateError, InvalidAssessmentResultError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(_assessment_to_dto(assessment))


class CompleteAssessmentHandler(
    CommandHandler[CompleteAssessmentCommand, Result[AssessmentDTO, Failure]]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CompleteAssessmentCommand
    ) -> Result[AssessmentDTO, Failure]:
        assessment = self._repository.get_by_id(command.assessment_id)
        if assessment is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Assessment {command.assessment_id} not found",
                )
            )
        try:
            assessment.complete(completed_by=command.completed_by)
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(_assessment_to_dto(assessment))


class PublishAssessmentHandler(
    CommandHandler[PublishAssessmentCommand, Result[AssessmentDTO, Failure]]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: PublishAssessmentCommand
    ) -> Result[AssessmentDTO, Failure]:
        assessment = self._repository.get_by_id(command.assessment_id)
        if assessment is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Assessment {command.assessment_id} not found",
                )
            )
        try:
            assessment.publish(published_by=command.published_by)
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(_assessment_to_dto(assessment))


class RescheduleAssessmentHandler(
    CommandHandler[RescheduleAssessmentCommand, Result[AssessmentDTO, Failure]]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: RescheduleAssessmentCommand
    ) -> Result[AssessmentDTO, Failure]:
        assessment = self._repository.get_by_id(command.assessment_id)
        if assessment is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Assessment {command.assessment_id} not found",
                )
            )
        try:
            assessment.reschedule()
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(_assessment_to_dto(assessment))


class ReopenAssessmentHandler(
    CommandHandler[ReopenAssessmentCommand, Result[AssessmentDTO, Failure]]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: ReopenAssessmentCommand
    ) -> Result[AssessmentDTO, Failure]:
        assessment = self._repository.get_by_id(command.assessment_id)
        if assessment is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Assessment {command.assessment_id} not found",
                )
            )
        try:
            assessment.reopen(started_by=command.started_by)
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(_assessment_to_dto(assessment))


class AddNoteHandler(
    CommandHandler[AddNoteCommand, Result[AssessmentDTO, Failure]]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: AddNoteCommand
    ) -> Result[AssessmentDTO, Failure]:
        assessment = self._repository.get_by_id(command.assessment_id)
        if assessment is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Assessment {command.assessment_id} not found",
                )
            )
        assessment.add_note(
            author=command.author,
            content=command.content,
            category=command.category,
        )
        self._repository.update(assessment)
        self._uow.commit()
        return Result.success(_assessment_to_dto(assessment))


class GetAssessmentByIdHandler(
    QueryHandler[GetAssessmentByIdQuery, Result[AssessmentDTO, Failure]]
):
    def __init__(self, repository: AssessmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetAssessmentByIdQuery
    ) -> Result[AssessmentDTO, Failure]:
        assessment = self._repository.get_by_id(query.assessment_id)
        if assessment is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Assessment {query.assessment_id} not found",
                )
            )
        return Result.success(_assessment_to_dto(assessment))


class ListAssessmentsHandler(
    QueryHandler[ListAssessmentsQuery, Result[list[AssessmentDTO], Failure]]
):
    def __init__(self, repository: AssessmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAssessmentsQuery
    ) -> Result[list[AssessmentDTO], Failure]:
        assessments = self._repository.list_all()
        return Result.success([_assessment_to_dto(a) for a in assessments])


class ListAssessmentsByStatusHandler(
    QueryHandler[
        ListAssessmentsByStatusQuery, Result[list[AssessmentDTO], Failure]
    ]
):
    def __init__(self, repository: AssessmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAssessmentsByStatusQuery
    ) -> Result[list[AssessmentDTO], Failure]:
        assessments = self._repository.list_by_status(query.status)
        return Result.success([_assessment_to_dto(a) for a in assessments])


class ListAssessmentsByTypeHandler(
    QueryHandler[
        ListAssessmentsByTypeQuery, Result[list[AssessmentDTO], Failure]
    ]
):
    def __init__(self, repository: AssessmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAssessmentsByTypeQuery
    ) -> Result[list[AssessmentDTO], Failure]:
        assessments = self._repository.list_by_type(query.assessment_type)
        return Result.success([_assessment_to_dto(a) for a in assessments])


class ListAssessmentsByGroupHandler(
    QueryHandler[
        ListAssessmentsByGroupQuery, Result[list[AssessmentDTO], Failure]
    ]
):
    def __init__(self, repository: AssessmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAssessmentsByGroupQuery
    ) -> Result[list[AssessmentDTO], Failure]:
        assessments = self._repository.list_by_group(query.group_id)
        return Result.success([_assessment_to_dto(a) for a in assessments])


class ListAssessmentsByStudentHandler(
    QueryHandler[
        ListAssessmentsByStudentQuery, Result[list[AssessmentDTO], Failure]
    ]
):
    def __init__(self, repository: AssessmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAssessmentsByStudentQuery
    ) -> Result[list[AssessmentDTO], Failure]:
        assessments = self._repository.list_by_student(query.student_id)
        return Result.success([_assessment_to_dto(a) for a in assessments])
