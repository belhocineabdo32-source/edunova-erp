from __future__ import annotations

from app.application.teachers.commands import (
    CreateTeacherCommand,
    UpdateTeacherCommand,
)
from app.application.teachers.dtos import TeacherDTO
from app.application.teachers.queries import (
    GetTeacherByIdQuery,
    ListTeachersQuery,
)
from app.application.command import CommandHandler
from app.application.event_publisher import EventPublisher
from app.application.identity.commands import (
    DeactivateUserCommand,
    ReactivateUserCommand,
)
from app.application.identity.handlers import (
    DeactivateUserHandler,
    ReactivateUserHandler,
)
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.identity.entities.user import UserStatus
from app.domains.identity.repositories.identity_repositories import (
    IUserRepository,
)
from app.domains.identity.value_objects.email import Email
from app.domains.shared.result import Failure, Result
from app.domains.teachers.entities.teacher import Teacher
from app.domains.teachers.identifiers import TeacherId
from app.domains.teachers.repositories import TeacherRepository


def _not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _conflict(message: str) -> Failure:
    return Failure(code="CONFLICT", message=message)


def _validation(message: str) -> Failure:
    return Failure(code="VALIDATION", message=message)


def _teacher_dto(entity: Teacher) -> TeacherDTO:
    return TeacherDTO(
        id=str(entity.id),
        tenant_id=entity.tenant_id,
        user_id=entity.user_id,
        employee_code=entity.employee_code,
        first_name=entity.first_name,
        last_name=entity.last_name,
        email=entity.email,
        phone=entity.phone,
        specialization=entity.specialization,
        qualification=entity.qualification,
        hire_date=entity.hire_date,
        salary=entity.salary,
        is_active=entity.is_active,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
        version=entity.version,
    )


class CreateTeacherHandler(
    CommandHandler[CreateTeacherCommand, Result[TeacherDTO, Failure]]
):
    """Ratified command (ADR-041 §11) — creates the Teacher row
    (``is_active=true`` — legacy schema truth). Uniqueness of
    ``employee_code`` per tenant -> CONFLICT 409 (dual-enforced by the
    pre-existing live PG unique ``ix_teachers_employee_code``).
    Identity provisioning + the legacy anchor row are created BEFORE
    this command (identity-first, ID-008 certified flow) — this handler
    persists ONLY the Teacher aggregate (single-writer — RT-6).
    Publishes TeacherCreated post-commit (ADR-041 §17)."""

    def __init__(
        self,
        repository: TeacherRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher

    def handle(
        self, command: CreateTeacherCommand
    ) -> Result[TeacherDTO, Failure]:
        if self._repository.find_by_employee_code(
            command.tenant_id, command.employee_code
        ) is not None:
            return Result.failure(
                _conflict(
                    f"Teacher employee code already exists: "
                    f"{command.employee_code}"
                )
            )
        entity = Teacher.create(
            tenant_id=command.tenant_id,
            user_id=command.user_id,
            employee_code=command.employee_code,
            first_name=command.first_name,
            last_name=command.last_name,
            email=command.email,
            phone=command.phone,
            specialization=command.specialization,
            qualification=command.qualification,
            hire_date=command.hire_date,
            salary=command.salary,
        )
        self._repository.add(entity)
        self._uow.commit()
        self._event_publisher.publish_many(entity.pull_events())
        return Result.success(_teacher_dto(entity))


class UpdateTeacherHandler(
    CommandHandler[UpdateTeacherCommand, Result[TeacherDTO, Failure]]
):
    """Ratified command (ADR-041 §11) — field edits + the ``is_active``
    lifecycle edge via PUT /teachers/{teacher_id}:

    * deactivate (``is_active`` true -> false): Identity suspension
      FIRST (DeactivateUserCommand — SUSPENDED + credentials
      deactivated + auth blocked, RT-2), then the authoritative
      business boolean flips. Fail-closed order: a mid-request
      failure leaves the principal suspended, never active-with-
      business-gone (R-01 direction). Idempotent: an already-SUSPENDED
      principal skips the disable (retry-safe).
    * reactivate (false -> true): the business boolean flips FIRST,
      then Identity ``User.reactivate()`` (SUSPENDED -> ACTIVE +
      credentials restored, same record — RT-5, no re-provisioning,
      no forced password reset). Fail-closed order: a failure leaves
      the principal suspended (cannot authenticate), never
      active-with-business-gone. Idempotent: an already-ACTIVE
      principal skips the reactivate.
    * ``inactive -> inactive`` edits rejected (400 — no status
      machine, RT-8; classes precedent ADR-039 R-07).
    * ``active -> active`` is a no-op (classes precedent).
    * roles/membership are preserved and inert while SUSPENDED (RT-3 —
      Identity status gate precedes authorization, certified behavior;
      this handler never touches assignments).
    * publishes TeacherUpdated / TeacherDeactivated /
      TeacherReactivated post-commit (ADR-041 §17).
    """

    def __init__(
        self,
        repository: TeacherRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        deactivate_user_handler: DeactivateUserHandler,
        reactivate_user_handler: ReactivateUserHandler,
        identity_user_repository: IUserRepository,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._deactivate_user_handler = deactivate_user_handler
        self._reactivate_user_handler = reactivate_user_handler
        self._identity_user_repository = identity_user_repository

    def handle(
        self, command: UpdateTeacherCommand
    ) -> Result[TeacherDTO, Failure]:
        entity = self._repository.get_by_id(TeacherId(command.teacher_id))
        if entity is None or entity.tenant_id != command.tenant_id:
            return Result.failure(
                _not_found("Teacher", command.teacher_id)
            )
        # ``inactive -> inactive``: rejected — ACTIVE <-> INACTIVE only
        # (RT-8 — no status machine; a PUT re-affirming a soft-terminal
        # state is a 400, not a no-op; classes precedent ADR-039 R-07).
        if command.is_active is False and not entity.is_active:
            return Result.failure(
                _validation(
                    f"Teacher is already inactive {command.teacher_id}"
                )
            )
        deactivating = command.is_active is False and entity.is_active
        reactivating = command.is_active is True and not entity.is_active

        if deactivating:
            # Identity FIRST (fail-closed — RT-2). The principal is
            # looked up by the Identity-owned email (the business row
            # does not carry the principal id; exactly one principal
            # per email, provisioning-invariant).
            failure = self._suspend_identity(entity)
            if failure is not None:
                return Result.failure(failure)
            entity.deactivate()
        elif reactivating:
            entity.reactivate()
            # Identity LAST (fail-closed — a failed reactivation leaves
            # the principal suspended; auth stays blocked).
            failure = self._reactivate_identity(entity)
            if failure is not None:
                return Result.failure(failure)

        if (
            command.first_name is not None
            or command.last_name is not None
            or command.phone is not None
            or command.specialization is not None
            or command.qualification is not None
            or command.hire_date is not None
            or command.salary is not None
        ):
            entity.update(
                first_name=command.first_name,
                last_name=command.last_name,
                phone=command.phone,
                specialization=command.specialization,
                qualification=command.qualification,
                hire_date=command.hire_date,
                salary=command.salary,
            )
        self._repository.update(entity)
        self._uow.commit()
        self._event_publisher.publish_many(entity.pull_events())
        return Result.success(_teacher_dto(entity))

    def _suspend_identity(
        self, entity: Teacher
    ) -> Failure | None:
        """Coordinate the EXISTING Identity suspension machinery
        (RT-2). Idempotent: an already-SUSPENDED principal skips the
        disable (retry-safe after a mid-request failure). Returns the
        Failure to abort the operation with, or None on success."""
        user = self._identity_user_repository.get_by_email(
            Email(value=entity.email)
        )
        if user is None:
            return _conflict(
                f"Identity principal missing for teacher "
                f"{entity.employee_code} (provisioning invariant "
                f"violated)"
            )
        if user.status == UserStatus.SUSPENDED:
            return None
        result = self._deactivate_user_handler.handle(
            DeactivateUserCommand(
                str(user.id), reason="Teacher deactivated (RT-1)"
            )
        )
        if result.is_failure:
            return result.error_or_none()
        return None

    def _reactivate_identity(
        self, entity: Teacher
    ) -> Failure | None:
        """Coordinate the existing ``User.reactivate()`` machinery
        (RT-5 — same record, credentials restored). Idempotent: an
        already-ACTIVE principal skips the reactivate. Returns the
        Failure to abort the operation with, or None on success."""
        user = self._identity_user_repository.get_by_email(
            Email(value=entity.email)
        )
        if user is None:
            return _conflict(
                f"Identity principal missing for teacher "
                f"{entity.employee_code} (provisioning invariant "
                f"violated)"
            )
        if user.status == UserStatus.ACTIVE:
            return None
        result = self._reactivate_user_handler.handle(
            ReactivateUserCommand(str(user.id))
        )
        if result.is_failure:
            return result.error_or_none()
        return None


class GetTeacherByIdHandler(
    QueryHandler[GetTeacherByIdQuery, Result[TeacherDTO, Failure]]
):
    """Ratified query (ADR-041 §11) — tenant-scoped read (404 parity,
    no cross-tenant disclosure; the API layer probes ownership for the
    403/404 distinction)."""

    def __init__(self, repository: TeacherRepository) -> None:
        self._repository = repository

    def handle(
        self, query: GetTeacherByIdQuery
    ) -> Result[TeacherDTO, Failure]:
        entity = self._repository.get_by_id(TeacherId(query.teacher_id))
        if entity is None or entity.tenant_id != query.tenant_id:
            return Result.failure(_not_found("Teacher", query.teacher_id))
        return Result.success(_teacher_dto(entity))


class ListTeachersHandler(
    QueryHandler[ListTeachersQuery, Result[tuple[list[TeacherDTO], int], Failure]]
):
    """Ratified query (ADR-041 §11) — tenant-scoped paged listing with
    the legacy employee_code search filter (page/page_size/total
    parity preserved verbatim)."""

    def __init__(self, repository: TeacherRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListTeachersQuery
    ) -> Result[tuple[list[TeacherDTO], int], Failure]:
        entities, total = self._repository.list_by_tenant(
            query.tenant_id,
            page=query.page,
            page_size=query.page_size,
            search=query.search,
        )
        return Result.success(([_teacher_dto(e) for e in entities], total))
