from __future__ import annotations

from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.student.commands import (
    CreateStudentCommand,
    UpdateStudentCommand,
)
from app.application.student.dtos import StudentDTO
from app.application.student.queries import (
    GetStudentByIdQuery,
    ListStudentsQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.result import Failure, Result
from app.domains.student.entities.student import (
    Student,
    StudentStatus,
)
from app.domains.student.identifiers import StudentId
from app.domains.student.repositories import StudentRepository


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _conflict(message: str) -> Failure:
    return Failure(code="CONFLICT", message=message)


def _validation(message: str) -> Failure:
    return Failure(code="VALIDATION", message=message)


def _student_dto(student: Student) -> StudentDTO:
    return StudentDTO(
        id=str(student.id),
        tenant_id=student.tenant_id,
        student_code=student.student_code,
        first_name=student.first_name,
        last_name=student.last_name,
        gender=student.gender.name,
        birth_date=student.birth_date,
        email=student.email,
        phone=student.phone,
        address=student.address,
        guardian_name=student.guardian_name,
        guardian_phone=student.guardian_phone,
        enrollment_date=student.enrollment_date,
        status=student.status.name,
        created_at=student.created_at,
        updated_at=student.updated_at,
        version=student.version,
    )


class CreateStudentHandler(
    CommandHandler[CreateStudentCommand, Result[StudentDTO, Failure]]
):
    """Ratified command (ADR-037 §5) — creates the Student
    (``status=ACTIVE`` — legacy model default). Uniqueness of
    ``student_code`` per tenant -> CONFLICT 409 (R-2; dual-enforced by
    the live PG unique ``uq_students_school_id_student_code``).
    Publishes StudentCreated post-commit (ADR-037 §7). No reference
    validator — Students is the identity anchor; consumers validate
    through their own frozen readers (ADR-037 §6)."""

    def __init__(
        self,
        repository: StudentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateStudentCommand
    ) -> Result[StudentDTO, Failure]:
        if self._repository.find_by_student_code(
            command.tenant_id, command.student_code
        ) is not None:
            return Result.failure(
                _conflict(
                    f"Student code already exists: {command.student_code}"
                )
            )
        student = Student.create(
            tenant_id=command.tenant_id,
            student_code=command.student_code,
            first_name=command.first_name,
            last_name=command.last_name,
            gender=command.gender,
            birth_date=command.birth_date,
            email=command.email,
            phone=command.phone,
            address=command.address,
            guardian_name=command.guardian_name,
            guardian_phone=command.guardian_phone,
            enrollment_date=command.enrollment_date,
        )
        self._repository.add(student)
        self._uow.commit()
        self._event_publisher.publish_many(student.pull_events())
        return Result.success(_student_dto(student))


class UpdateStudentHandler(
    CommandHandler[UpdateStudentCommand, Result[StudentDTO, Failure]]
):
    """Ratified command (ADR-037 §5) — field edits + the status
    lifecycle edge via PUT /students/{id}:

    * ``student_code`` uniqueness probe (409 — cross-student only, R-2)
    * deactivate-guard (ADR-037 R-3): ACTIVE -> soft-terminal is
      rejected (409) while the student has live references (raw COUNT
      probe over non-terminal enrollments + any admission request + any
      assessment roster row)
    * reactivate (soft-terminal -> ACTIVE) is unrestrained (ADR-037 §5)
    * transitions between non-ACTIVE states are rejected (400 — the
      lifecycle is ACTIVE <-> INACTIVE ONLY, no status machine)
    * publishes StudentUpdated / StudentDeactivated / StudentActivated
      post-commit (ADR-037 §7).
    """

    def __init__(
        self,
        repository: StudentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: UpdateStudentCommand
    ) -> Result[StudentDTO, Failure]:
        student = self._repository.get_by_id(
            StudentId(command.student_id)
        )
        if student is None or student.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Student", command.student_id)
            )
        if (
            command.student_code is not None
            and command.student_code != student.student_code
            and self._repository.find_by_student_code(
                command.tenant_id, command.student_code
            )
            is not None
        ):
            return Result.failure(
                _conflict(
                    f"Student code already exists: {command.student_code}"
                )
            )
        # Status lifecycle edge (ADR-037 §5) — ACTIVE <-> INACTIVE ONLY.
        target_status = (
            StudentStatus.from_pg(command.status)
            if command.status is not None
            else None
        )
        if target_status is not None and target_status is not student.status:
            if student.status is StudentStatus.ACTIVE:
                # ACTIVE -> soft-terminal: the deactivate-guard.
                references = self._repository.count_references(
                    command.tenant_id, command.student_id
                )
                if references:
                    return Result.failure(
                        _conflict(
                            f"Student {command.student_id} is referenced "
                            f"by {references} live enrollment(s)/admission "
                            "request(s)/assessment roster row(s) and "
                            "cannot be deactivated"
                        )
                    )
            elif target_status is not StudentStatus.ACTIVE:
                # soft-terminal -> different soft-terminal: rejected —
                # no status machine (ADR-037 §5).
                return Result.failure(
                    _validation(
                        "Transition between inactive states is not "
                        "supported: "
                        f"{student.status.name} -> {target_status.name}"
                    )
                )

        if any(
            v is not None
            for v in (
                command.student_code,
                command.first_name,
                command.last_name,
                command.gender,
                command.birth_date,
                command.email,
                command.phone,
                command.address,
                command.guardian_name,
                command.guardian_phone,
            )
        ):
            student.update(
                student_code=command.student_code,
                first_name=command.first_name,
                last_name=command.last_name,
                gender=command.gender,
                birth_date=command.birth_date,
                email=command.email,
                phone=command.phone,
                address=command.address,
                guardian_name=command.guardian_name,
                guardian_phone=command.guardian_phone,
            )
        if (
            target_status is not None
            and target_status is not student.status
        ):
            if student.status is StudentStatus.ACTIVE:
                student.deactivate(target_status)
            elif target_status is StudentStatus.ACTIVE:
                student.activate()
        self._repository.update(student)
        self._uow.commit()
        self._event_publisher.publish_many(student.pull_events())
        return Result.success(_student_dto(student))


class GetStudentByIdHandler(
    QueryHandler[GetStudentByIdQuery, Result[StudentDTO, Failure]]
):
    def __init__(self, repository: StudentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetStudentByIdQuery
    ) -> Result[StudentDTO, Failure]:
        student = self._repository.get_by_id(
            StudentId(query.student_id)
        )
        if student is None or student.tenant_id != query.tenant_id:
            return Result.failure(
                _not_found("Student", query.student_id)
            )
        return Result.success(_student_dto(student))


class ListStudentsHandler(
    QueryHandler[ListStudentsQuery, Result[list[StudentDTO], Failure]]
):
    def __init__(self, repository: StudentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListStudentsQuery
    ) -> Result[list[StudentDTO], Failure]:
        students = self._repository.list_by_tenant(query.tenant_id)
        return Result.success([_student_dto(s) for s in students])