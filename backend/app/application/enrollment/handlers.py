from app.application.command import CommandHandler
from app.application.enrollment.commands import (
    ActivateEnrollmentCommand,
    AssignGroupEnrollmentCommand,
    CancelEnrollmentCommand,
    CompleteEnrollmentCommand,
    CreateEnrollmentCommand,
    FailEnrollmentCommand,
    PauseEnrollmentCommand,
    PromoteEnrollmentCommand,
    ResumeEnrollmentCommand,
    TransferEnrollmentCommand,
    WithdrawEnrollmentCommand,
)
from app.application.enrollment.dtos import EnrollmentDTO
from app.application.enrollment.queries import (
    GetEnrollmentByIdQuery,
    ListEnrollmentsByGroupQuery,
    ListEnrollmentsByStatusQuery,
    ListEnrollmentsByStudentQuery,
    ListEnrollmentsPageQuery,
    ListEnrollmentsQuery,
)
from app.application.event_publisher import EventPublisher
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.exceptions import InvalidEnrollmentStateError
from app.domains.enrollment.repositories import (
    EnrollmentPageRepository,
    EnrollmentRepository,
)
from app.domains.shared.result import Failure, Result


def _enrollment_to_dto(enrollment: Enrollment) -> EnrollmentDTO:
    return EnrollmentDTO(
        id=str(enrollment.id),
        student_id=enrollment.student_id,
        subject_id=enrollment.subject_id,
        program_id=enrollment.program_id,
        level_id=enrollment.level_id,
        tenant_id=enrollment.tenant_id,
        group_id=enrollment.group_id,
        level_code=enrollment.level_code,
        level_name=enrollment.level_name,
        enrollment_number=enrollment.enrollment_number,
        status=enrollment.status,
        version=enrollment.version,
        created_at=enrollment.created_at,
        updated_at=enrollment.updated_at,
    )


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, InvalidEnrollmentStateError):
        return Failure(code="INVALID_STATE", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _not_found(enrollment_id: object) -> Failure:
    return Failure(
        code="NOT_FOUND", message=f"Enrollment {enrollment_id} not found",
    )


def _label(code: str | None, name: str | None, fallback: str) -> str:
    """Human-readable reference label; never submit a bare UUID when a
    code/name pair is available."""
    if code and name:
        return f"{code} · {name}"
    if code:
        return str(code)
    if name:
        return str(name)
    return fallback


def _ref_label(ref: object | None, fallback: str) -> str:
    """``_label`` over an optional academic reference row."""
    if ref is None:
        return fallback
    return _label(getattr(ref, "code", None), getattr(ref, "name", None), fallback)


def _optional_context_label(
    ref: object | None, ref_id: str | None, kind: str,
) -> str:
    if ref_id is None:
        return f"(no {kind} selected)"
    return _ref_label(ref, ref_id)


class _EnrollmentReferenceValidator:
    """ACADEMIC-01 / D2 — enrollment academic-context integrity.

    Subject is always required. Program and Level are optional, but an
    enrollment never combines unrelated academic entities:

    * student / subject must exist in the same tenant
    * an optional program must exist in the same tenant and may not belong to
      a different recorded Subject
    * an optional level requires its program, must exist in the same tenant,
      and must resolve level -> curriculum -> program consistently
    * the denormalized ``level_code`` / ``level_name`` must match the linked
      level, and must be empty when no level is selected
    * an optional group must have exactly the same nullable subject / program /
      level coordinates as the enrollment

    A Program whose ``subject_id`` is NULL remains usable under an explicitly
    chosen Subject (R-2/D1 held-program behavior); NULL is never treated as
    membership of every Subject and no mapping is inferred.
    """

    def __init__(
        self,
        students,
        subjects,
        programs,
        levels,
        curricula,
        groups,
    ) -> None:
        self._students = students
        self._subjects = subjects
        self._programs = programs
        self._levels = levels
        self._curricula = curricula
        self._groups = groups

    def _tenant_failure(self, kind: str, label: str) -> Failure:
        return Failure(
            code="VALIDATION",
            message=f"{kind} {label} not found in tenant",
        )

    def validate(
        self,
        tenant_id: str,
        student_id: str,
        subject_id: str,
        program_id: str | None,
        level_id: str | None,
        level_code: str | None,
        level_name: str | None,
        group_id: str | None,
    ) -> Failure | None:
        student = self._students.get_by_id(student_id)
        if student is None or student.school_id != tenant_id:
            return self._tenant_failure("Student", student_id)

        subject = self._subjects.get_by_id(subject_id)
        if subject is None or subject.school_id != tenant_id:
            return self._tenant_failure("Subject", subject_id)

        normalized_level_code = level_code or ""
        normalized_level_name = level_name or ""

        program = None
        if program_id is not None:
            program = self._programs.get_by_id(program_id)
            if program is None or program.school_id != tenant_id:
                return self._tenant_failure("Program", program_id)
            recorded_subject_id = getattr(program, "subject_id", None)
            if recorded_subject_id is not None and recorded_subject_id != subject_id:
                return Failure(
                    code="VALIDATION",
                    message=(
                        f"Program {_label(program.code, program.name, program_id)} "
                        f"does not belong to subject "
                        f"{_ref_label(subject, subject_id)}"
                    ),
                )

        level = None
        if level_id is not None:
            if program_id is None:
                return Failure(
                    code="VALIDATION",
                    message="Level requires a Program",
                )
            level = self._levels.get_by_id(level_id)
            if level is None or level.school_id != tenant_id:
                return self._tenant_failure("Level", level_id)

            # Level → Curriculum → Program resolution (ADR-044 Phase 1 Q2 parity).
            curriculum = self._curricula.get_by_id(level.curriculum_id)
            if curriculum is None or curriculum.school_id != tenant_id:
                return self._tenant_failure("Curriculum", level.curriculum_id)
            if curriculum.program_id != program_id:
                return Failure(
                    code="VALIDATION",
                    message=(
                        f"Level {_label(level.code, level.name, level_id)} does not "
                        f"belong to program {_label(program.code, program.name, program_id)} "
                        "(level↔program consistency via curriculum)"
                    ),
                )

            # The stored denormalized snapshot must reflect the linked level.
            if (level.code or "") != normalized_level_code or (
                level.name or ""
            ) != normalized_level_name:
                return Failure(
                    code="VALIDATION",
                    message=(
                        f"Level code/name does not match the selected level "
                        f"{_label(level.code, level.name, level_id)}"
                    ),
                )
        elif normalized_level_code or normalized_level_name:
            return Failure(
                code="VALIDATION",
                message=(
                    "Level code/name must be empty when no level is selected"
                ),
            )

        if group_id:
            return self._check_group(
                tenant_id,
                group_id,
                subject_id=subject_id,
                program_id=program_id,
                level_id=level_id,
                subject=subject,
                program=program,
                level=level,
            )
        return None

    def _check_group(
        self,
        tenant_id: str,
        group_id: str,
        *,
        subject_id: str,
        program_id: str | None,
        level_id: str | None,
        subject: object | None = None,
        program: object | None = None,
        level: object | None = None,
    ) -> Failure | None:
        """ACADEMIC-01 / D2 — a group reference must exist inside the tenant and
        sit on the *same* nullable academic coordinates as the enrollment.

        ``subject`` / ``program`` / ``level`` are label-only hints: the create
        path has already resolved them, the assignment path has not, so they
        are fetched lazily and used solely to build a human-readable message
        (never to widen or narrow the rule itself).
        """
        group = self._groups.get_by_id(group_id)
        if group is None or group.school_id != tenant_id:
            return self._tenant_failure("Group", group_id)
        group_label = _label(group.code, group.name, group_id)

        if group.subject_id != subject_id:
            subject = subject or self._subjects.get_by_id(subject_id)
            return Failure(
                code="VALIDATION",
                message=(
                    f"Group {group_label} does not belong to subject "
                    f"{_ref_label(subject, subject_id)}"
                ),
            )
        if group.program_id != program_id:
            if program_id is not None and program is None:
                program = self._programs.get_by_id(program_id)
            return Failure(
                code="VALIDATION",
                message=(
                    f"Group {group_label} does not belong to program "
                    f"{_optional_context_label(program, program_id, 'program')}"
                ),
            )
        if group.level_id != level_id:
            if level_id is not None and level is None:
                level = self._levels.get_by_id(level_id)
            return Failure(
                code="VALIDATION",
                message=(
                    f"Group {group_label} does not belong to level "
                    f"{_optional_context_label(level, level_id, 'level')}"
                ),
            )
        return None

    def validate_group_assignment(
        self,
        tenant_id: str,
        group_id: str,
        subject_id: str,
        program_id: str | None,
        level_id: str | None,
    ) -> Failure | None:
        """ACADEMIC-01 for ADR-029 §6.2 group assignment / reassignment.

        The academic coordinates come from the *persisted* enrollment, never
        from the request body, so a client cannot widen its own context to
        make an incompatible group acceptable.
        """
        return self._check_group(
            tenant_id,
            group_id,
            subject_id=subject_id,
            program_id=program_id,
            level_id=level_id,
        )

    def validate_group_exists(
        self, tenant_id: str, group_id: str,
    ) -> Failure | None:
        """Existence + tenant ownership only.

        Used by the ADR-029 §7.2 terminal transfer, whose destination group is
        deliberately *not* constrained to the enrollment's own academic
        coordinates: transferring a student onto a different subject/level is
        the point of a terminal transfer, and no ratified rule restricts it.
        A non-existent or cross-tenant destination is never valid, so that
        much is enforced here.
        """
        group = self._groups.get_by_id(group_id)
        if group is None or group.school_id != tenant_id:
            return self._tenant_failure("Group", group_id)
        return None


class CreateEnrollmentHandler(
    CommandHandler[CreateEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """Enforces the ADR-029 §6.5 open-enrollment invariant (409 semantics)
    and the ACADEMIC-01 academic-context integrity rule (backend
    authoritative)."""

    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
        validator: _EnrollmentReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(
        self, command: CreateEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        integrity_failure = self._validator.validate(
            tenant_id=command.tenant_id,
            student_id=command.student_id,
            subject_id=command.subject_id,
            program_id=command.program_id,
            level_id=command.level_id,
            level_code=command.level_code,
            level_name=command.level_name,
            group_id=command.group_id,
        )
        if integrity_failure is not None:
            return Result.failure(integrity_failure)

        if self._repository.has_open_for_student_subject(
            command.tenant_id, command.student_id, command.subject_id
        ):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        "This student is already enrolled in this academic "
                        "program and subject. Close the current enrollment "
                        "before creating a new one."
                    ),
                )
            )
        try:
            enrollment = Enrollment.create(
                student_id=command.student_id,
                subject_id=command.subject_id,
                program_id=command.program_id,
                level_id=command.level_id,
                level_code=command.level_code or "",
                level_name=command.level_name or "",
                tenant_id=command.tenant_id,
                group_id=command.group_id,
                initial_status=command.initial_status,
                enrollment_id=command.enrollment_id,
                enrollment_number=command.enrollment_number,
            )
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.add(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class ActivateEnrollmentHandler(
    CommandHandler[ActivateEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: ActivateEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.activate()
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class AssignGroupEnrollmentHandler(
    CommandHandler[AssignGroupEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """ADR-029 §6.2 — stay-active group assignment/reassignment.

    ACADEMIC-01 — the destination group is validated server-side against the
    *persisted* enrollment's academic coordinates (tenant + subject + program
    + level). Frontend narrowing of the group picker is a convenience, never
    the authorization or the business rule.
    """

    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
        validator: _EnrollmentReferenceValidator | None = None,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(
        self, command: AssignGroupEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        if self._validator is not None:
            failure = self._validator.validate_group_assignment(
                enrollment.tenant_id,
                command.group_id,
                enrollment.subject_id,
                enrollment.program_id,
                enrollment.level_id,
            )
            if failure is not None:
                return Result.failure(failure)
        try:
            enrollment.assign_group(command.group_id)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class PauseEnrollmentHandler(
    CommandHandler[PauseEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """ADR-029 §6.2 — ACTIVE -> PAUSED."""

    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: PauseEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.pause()
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class ResumeEnrollmentHandler(
    CommandHandler[ResumeEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """ADR-029 §6.2 — PAUSED -> ACTIVE."""

    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: ResumeEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.resume()
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class PromoteEnrollmentHandler(
    CommandHandler[PromoteEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: PromoteEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.promote(
                next_level_code=command.next_level_code,
                next_level_name=command.next_level_name,
            )
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class TransferEnrollmentCommandHandler(
    CommandHandler[TransferEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    """Terminal transfer — ACTIVE -> TRANSFERRED (ADR-029 §7.2, terminal).

    No automatic re-enrollment: the aggregate ends in the terminal state and
    the new group reference travels in ``EnrollmentTransferred`` only.
    Stay-active transfers use AssignGroupEnrollmentCommand (ADR-029 §6.2).

    ACADEMIC-01 boundary: the destination group must exist inside the tenant,
    but its academic coordinates are deliberately NOT constrained to the
    enrollment's own subject/program/level — a terminal transfer exists
    precisely to move a student elsewhere, and no ratified rule narrows it.
    """

    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
        validator: _EnrollmentReferenceValidator | None = None,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._validator = validator

    def handle(
        self, command: TransferEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        if self._validator is not None and command.new_group_id:
            failure = self._validator.validate_group_exists(
                enrollment.tenant_id, command.new_group_id,
            )
            if failure is not None:
                return Result.failure(failure)
        try:
            enrollment.transfer(new_group_id=command.new_group_id)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class WithdrawEnrollmentHandler(
    CommandHandler[WithdrawEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: WithdrawEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.withdraw(reason=command.reason)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class FailEnrollmentHandler(
    CommandHandler[FailEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: FailEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.fail(reason=command.reason)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class CancelEnrollmentHandler(
    CommandHandler[CancelEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CancelEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.cancel(reason=command.reason)
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class CompleteEnrollmentHandler(
    CommandHandler[CompleteEnrollmentCommand, Result[EnrollmentDTO, Failure]]
):
    def __init__(
        self, repository: EnrollmentRepository,
        uow: UnitOfWork, event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CompleteEnrollmentCommand,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(command.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(command.enrollment_id))
        try:
            enrollment.complete()
        except InvalidEnrollmentStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(enrollment)
        self._uow.commit()
        self._event_publisher.publish_many(enrollment.pull_events())
        return Result.success(_enrollment_to_dto(enrollment))


class GetEnrollmentByIdHandler(
    QueryHandler[GetEnrollmentByIdQuery, Result[EnrollmentDTO, Failure]]
):
    def __init__(self, repository: EnrollmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetEnrollmentByIdQuery,
    ) -> Result[EnrollmentDTO, Failure]:
        enrollment = self._repository.get_by_id(query.enrollment_id)
        if enrollment is None:
            return Result.failure(_not_found(query.enrollment_id))
        return Result.success(_enrollment_to_dto(enrollment))


class ListEnrollmentsHandler(
    QueryHandler[ListEnrollmentsQuery, Result[list[EnrollmentDTO], Failure]]
):
    def __init__(self, repository: EnrollmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListEnrollmentsQuery,
    ) -> Result[list[EnrollmentDTO], Failure]:
        enrollments = self._repository.list_all()
        return Result.success([_enrollment_to_dto(e) for e in enrollments])


class ListEnrollmentsByStatusHandler(
    QueryHandler[ListEnrollmentsByStatusQuery, Result[list[EnrollmentDTO], Failure]]
):
    def __init__(self, repository: EnrollmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListEnrollmentsByStatusQuery,
    ) -> Result[list[EnrollmentDTO], Failure]:
        enrollments = self._repository.list_by_status(query.status)
        return Result.success([_enrollment_to_dto(e) for e in enrollments])


class ListEnrollmentsByStudentHandler(
    QueryHandler[ListEnrollmentsByStudentQuery, Result[list[EnrollmentDTO], Failure]]
):
    def __init__(self, repository: EnrollmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListEnrollmentsByStudentQuery,
    ) -> Result[list[EnrollmentDTO], Failure]:
        enrollments = self._repository.list_by_student(query.student_id)
        return Result.success([_enrollment_to_dto(e) for e in enrollments])


class ListEnrollmentsByGroupHandler(
    QueryHandler[ListEnrollmentsByGroupQuery, Result[list[EnrollmentDTO], Failure]]
):
    """ACT-10 (E-5): a group roster as one bounded query.

    Reads only; the repository is tenant-scoped (ID-008A F4), so a group
    id belonging to another tenant simply matches nothing. Returning a
    count from this list is NOT an occupancy check - group capacity and
    demand thresholds are NOT_DECIDED (G-2, G-7).
    """

    def __init__(self, repository: EnrollmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListEnrollmentsByGroupQuery,
    ) -> Result[list[EnrollmentDTO], Failure]:
        enrollments = self._repository.list_by_group(query.group_id)
        return Result.success([_enrollment_to_dto(e) for e in enrollments])


class ListEnrollmentsPageHandler(
    QueryHandler[ListEnrollmentsPageQuery, Result[list[EnrollmentDTO], Failure]]
):
    """CAP-02 - ``GET /enrollments`` as one bounded page.

    Takes the segregated ``EnrollmentPageRepository`` port so the paged read
    stays out of the ratified aggregate contract (CAP-01 precedent). The three
    optional predicates are the ones the route already resolves and carry the
    same meanings; this handler adds no filter of its own, and in particular
    ``group_id`` is the CURRENT group (ACT-10/E-5) - closed membership stays
    history. A page length is NOT an occupancy or capacity signal (G-2, G-7).

    Tenant scope is the repository's, resolved from the authenticated
    principal (ADR-027), so it is deliberately absent from the query.
    """

    def __init__(self, repository: EnrollmentPageRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListEnrollmentsPageQuery,
    ) -> Result[list[EnrollmentDTO], Failure]:
        enrollments = self._repository.list_page(
            status=query.status,
            student_id=query.student_id,
            group_id=query.group_id,
            limit=query.limit,
            offset=query.offset,
        )
        return Result.success([_enrollment_to_dto(e) for e in enrollments])


# Backwards-compatible alias (package exports kept stable).
TransferEnrollmentHandler = TransferEnrollmentCommandHandler
