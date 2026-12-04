from __future__ import annotations

from datetime import UTC, datetime

from app.application.assessment.commands import (
    AddAssessmentNoteCommand,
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
    AssessmentNoteDTO,
    AssessmentResultDTO,
)
from app.application.assessment.queries import (
    GetAssessmentByIdQuery,
    ListAssessmentsByGroupQuery,
    ListAssessmentsByStatusQuery,
    ListAssessmentsByStudentQuery,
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
    InvalidAssessmentConfigurationError,
    InvalidAssessmentResultError,
    InvalidAssessmentStateError,
)
from app.domains.assessment.identifiers import AssessmentId
from app.domains.assessment.repositories import AssessmentRepository
from app.domains.shared.result import Failure, Result
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.group_repository import GroupRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository

# Legacy ORM repositories used READ-ONLY for the cross-BC reference probes
# (ADR-034 §5.4 — frozen readers; single-writer discipline retained:
# assessment writes only its own tables). Level↔program pairing parity is
# BCMP-003 precedent (level belongs to program — ADR-034 §8).


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidAssessmentStateError):
        # ADR-034 §5.5 item 5 / §16 exit criteria — lifecycle violations
        # are state conflicts: 409 ("lifecycle 409"). BCMP-007A F-1
        # closure: the ADR contract is authoritative over the inherited
        # admission 400 mapping (report of BCMP-007R).
        return Failure(code="CONFLICT", message=str(e))
    if isinstance(
        e,
        (
            InvalidAssessmentConfigurationError,
            InvalidAssessmentResultError,
        ),
    ):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _result_dto(result: AssessmentResult) -> AssessmentResultDTO:
    return AssessmentResultDTO(
        id=str(result.id),
        tenant_id=result.tenant_id,
        assessment_id=result.assessment_id,
        student_id=result.student_id,
        overall_score=result.overall_score,
        overall_grade=result.overall_grade,
        pass_fail=result.pass_fail,
        teacher_comments=result.teacher_comments,
        recorded_by=result.recorded_by,
        recorded_at=result.recorded_at,
    )


def _note_dto(note: AssessmentNote) -> AssessmentNoteDTO:
    return AssessmentNoteDTO(
        id=str(note.id),
        tenant_id=note.tenant_id,
        assessment_id=note.assessment_id,
        content=note.content,
        created_by=note.created_by,
        created_at=note.created_at,
    )


def _assessment_dto(assessment: Assessment) -> AssessmentDTO:
    return AssessmentDTO(
        id=str(assessment.id),
        tenant_id=assessment.tenant_id,
        subject_id=assessment.subject_id,
        program_id=assessment.program_id,
        level_id=assessment.level_id,
        status=assessment.status,
        group_id=assessment.group_id,
        scheduled_date=assessment.scheduled_date,
        created_at=assessment.created_at,
        updated_at=assessment.updated_at,
        version=assessment.version,
        results=tuple(_result_dto(r) for r in assessment.results),
        notes=tuple(_note_dto(n) for n in assessment.notes),
    )


class _AssessmentReferenceValidator:
    """ADR-034 §5.4 invariants 1–4 (read-only, BCMP-004/005/006
    ``_ReferenceValidator`` precedent — parity 404), extended for D2-C
    optional academic depth:

    1. ``subject_id`` (when present) references an existing same-tenant
       subject -> 404
    2. ``program_id`` (when present) references an existing same-tenant
       program -> 404; if both ``subject_id`` and ``program_id`` are
       present and ``program.subject_id`` is not None, they must match
    3. ``level_id`` (when present) references an existing same-tenant
       level -> 404 (plus level↔program pairing parity, ADR-034 §8 —
       BCMP-003 precedent -> INVALID_STATE 422); requires ``program_id``
    4. ``group_id`` (when present) references an existing same-tenant
       group -> 404
    5. every ``student_id`` in the roster references an existing
       same-tenant student -> 404 (the roster is persisted as per-student
       result rows — no unanchored results)

    At least one of ``subject_id`` or ``program_id`` is required (D2-C:
    Subject-only assessments store ``subject_id``; existing program/level
    assessments keep their anchors).
    """

    def __init__(
        self,
        programs: ProgramRepository,
        levels: LevelRepository,
        curricula: CurriculumRepository,
        groups: GroupRepository,
        students: StudentRepository,
        subjects: SubjectRepository | None = None,
    ) -> None:
        self._programs = programs
        self._levels = levels
        self._curricula = curricula
        self._groups = groups
        self._students = students
        self._subjects = subjects

    def validate(
        self,
        tenant_id: str,
        student_ids: list[str],
        subject_id: str | None = None,
        program_id: str | None = None,
        level_id: str | None = None,
        group_id: str | None = None,
    ) -> Failure | None:
        if subject_id is None and program_id is None:
            return Failure(
                code="VALIDATION",
                message="subject_id or program_id is required",
            )

        if subject_id is not None and self._subjects is not None:
            subject = self._subjects.get_by_id(subject_id)
            if subject is None or subject.school_id != tenant_id:
                return _not_found("Subject", subject_id)

        program = None
        if program_id is not None:
            program = self._programs.get_by_id(program_id)
            if program is None or program.school_id != tenant_id:
                return _not_found("Program", program_id)
            # If both subject and program are present and program has a
            # recorded subject, they must match (R-2 integrity).
            recorded_subject_id = getattr(program, "subject_id", None)
            if (
                subject_id is not None
                and recorded_subject_id is not None
                and recorded_subject_id != subject_id
            ):
                return Failure(
                    code="INVALID_STATE",
                    message=(
                        f"Program {program_id} does not belong to subject "
                        f"{subject_id}"
                    ),
                )

        if level_id is not None:
            if program_id is None:
                return Failure(
                    code="INVALID_STATE",
                    message="level_id requires program_id",
                )
            level = self._levels.get_by_id(level_id)
            if level is None or level.school_id != tenant_id:
                return _not_found("Level", level_id)
            # ADR-044 Phase 1 (Q2): Level → Curriculum → Program resolution.
            curriculum = self._curricula.get_by_id(level.curriculum_id)
            if curriculum is None or curriculum.school_id != tenant_id:
                return _not_found("Curriculum", level.curriculum_id)
            if curriculum.program_id != program_id:
                return Failure(
                    code="INVALID_STATE",
                    message="The level does not belong to the program",
                )
        if group_id is not None:
            group = self._groups.get_by_id(group_id)
            if group is None or group.school_id != tenant_id:
                return _not_found("Group", group_id)
        for student_id in student_ids:
            student = self._students.get_by_id(student_id)
            if student is None or student.school_id != tenant_id:
                return _not_found("Student", student_id)
        return None


class CreateAssessmentHandler(
    CommandHandler[CreateAssessmentCommand, Result[AssessmentDTO, Failure]]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        validator: _AssessmentReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(
        self, command: CreateAssessmentCommand
    ) -> Result[AssessmentDTO, Failure]:
        failure = self._validator.validate(
            command.tenant_id,
            list(command.student_ids),
            subject_id=command.subject_id,
            program_id=command.program_id,
            level_id=command.level_id,
            group_id=command.group_id,
        )
        if failure is not None:
            return Result.failure(failure)
        try:
            assessment = Assessment.create(
                tenant_id=command.tenant_id,
                subject_id=command.subject_id,
                program_id=command.program_id,
                level_id=command.level_id,
                student_ids=command.student_ids,
                group_id=command.group_id,
                scheduled_date=command.scheduled_date,
            )
        except (InvalidAssessmentResultError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.add(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(
            _assessment_dto(assessment)
        )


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
        assessment = self._repository.get_by_id(
            AssessmentId(command.assessment_id)
        )
        if assessment is None or assessment.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Assessment", command.assessment_id)
            )
        try:
            assessment.start(started_by=command.started_by)
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(
            _assessment_dto(assessment)
        )


class RecordResultHandler(
    CommandHandler[RecordResultCommand, Result[AssessmentResultDTO, Failure]]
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
    ) -> Result[AssessmentResultDTO, Failure]:
        assessment = self._repository.get_by_id(
            AssessmentId(command.assessment_id)
        )
        if assessment is None or assessment.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Assessment", command.assessment_id)
            )
        try:
            assessment.record_result(
                student_id=command.student_id,
                overall_score=command.overall_score,
                overall_grade=command.overall_grade,
                pass_fail=command.pass_fail,
                teacher_comments=command.teacher_comments,
                recorded_by=command.recorded_by,
            )
        except (
            InvalidAssessmentResultError,
            InvalidAssessmentStateError,
        ) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        result = next(
            (r for r in assessment.results if r.student_id == command.student_id),
            None,
        )
        if result is None:
            return Result.failure(
                _not_found("AssessmentResult", command.student_id)
            )
        return Result.success(_result_dto(result))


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
        assessment = self._repository.get_by_id(
            AssessmentId(command.assessment_id)
        )
        if assessment is None or assessment.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Assessment", command.assessment_id)
            )
        try:
            assessment.complete(completed_by=command.completed_by)
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(
            _assessment_dto(assessment)
        )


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
        assessment = self._repository.get_by_id(
            AssessmentId(command.assessment_id)
        )
        if assessment is None or assessment.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Assessment", command.assessment_id)
            )
        try:
            assessment.publish(published_by=command.published_by)
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(
            _assessment_dto(assessment)
        )


class RescheduleAssessmentHandler(
    CommandHandler[
        RescheduleAssessmentCommand, Result[AssessmentDTO, Failure]
    ]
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
        assessment = self._repository.get_by_id(
            AssessmentId(command.assessment_id)
        )
        if assessment is None or assessment.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Assessment", command.assessment_id)
            )
        try:
            assessment.reschedule(command.scheduled_date)
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(
            _assessment_dto(assessment)
        )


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
        assessment = self._repository.get_by_id(
            AssessmentId(command.assessment_id)
        )
        if assessment is None or assessment.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Assessment", command.assessment_id)
            )
        try:
            assessment.reopen(started_by=command.started_by)
        except InvalidAssessmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        self._event_publisher.publish_many(assessment.pull_events())
        return Result.success(
            _assessment_dto(assessment)
        )


class AddAssessmentNoteHandler(
    CommandHandler[
        AddAssessmentNoteCommand, Result[AssessmentNoteDTO, Failure]
    ]
):
    def __init__(
        self,
        repository: AssessmentRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(
        self, command: AddAssessmentNoteCommand
    ) -> Result[AssessmentNoteDTO, Failure]:
        assessment = self._repository.get_by_id(
            AssessmentId(command.assessment_id)
        )
        if assessment is None or assessment.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Assessment", command.assessment_id)
            )
        try:
            note = assessment.add_note(
                content=command.content,
                created_at=datetime.now(UTC),
                created_by=command.created_by,
            )
        except (InvalidAssessmentConfigurationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assessment)
        self._uow.commit()
        return Result.success(_note_dto(note))


class GetAssessmentByIdHandler(
    QueryHandler[GetAssessmentByIdQuery, Result[AssessmentDTO, Failure]]
):
    def __init__(self, repository: AssessmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetAssessmentByIdQuery
    ) -> Result[AssessmentDTO, Failure]:
        assessment = self._repository.get_by_id(
            AssessmentId(query.assessment_id)
        )
        if assessment is None or assessment.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("Assessment", query.assessment_id)
            )
        return Result.success(_assessment_dto(assessment))


class ListAssessmentsHandler(
    QueryHandler[ListAssessmentsQuery, Result[list[AssessmentDTO], Failure]]
):
    def __init__(self, repository: AssessmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListAssessmentsQuery
    ) -> Result[list[AssessmentDTO], Failure]:
        assessments = self._repository.list_by_tenant(query.tenant_id)
        return Result.success(
            [
                _assessment_dto(a)
                for a in assessments
            ]
        )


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
        assessments = self._repository.list_by_status(
            query.tenant_id, query.status
        )
        return Result.success(
            [
                _assessment_dto(a)
                for a in assessments
            ]
        )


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
        assessments = self._repository.list_by_group(
            query.tenant_id, query.group_id
        )
        return Result.success(
            [
                _assessment_dto(a)
                for a in assessments
            ]
        )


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
        assessments = self._repository.list_by_student(
            query.tenant_id, query.student_id
        )
        return Result.success(
            [
                _assessment_dto(a)
                for a in assessments
            ]
        )