from __future__ import annotations

from app.application.command import CommandHandler
from app.application.query import QueryHandler
from app.application.teacher_assignment.commands import (
    AssignGroupTeacherCommand,
    EndGroupTeacherAssignmentCommand,
    EndTeacherSubjectCapabilityCommand,
    SetTeacherSubjectCapabilityCommand,
)
from app.application.teacher_assignment.dtos import (
    GroupTeacherAssignmentDTO,
    TeacherSubjectCapabilityDTO,
)
from app.application.teacher_assignment.queries import (
    ListGroupAssignmentsQuery,
    ListTeacherCapabilitiesQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.identifier import GroupId
from app.domains.shared.result import Failure, Result
from app.domains.subject.identifiers import SubjectId
from app.domains.teacher_assignment.entities.group_teacher_assignment import (
    GroupTeacherAssignment,
)
from app.domains.teacher_assignment.entities.teacher_subject_capability import (
    TeacherSubjectCapability,
)
from app.domains.teacher_assignment.identifiers import (
    GroupTeacherAssignmentId,
    TeacherSubjectCapabilityId,
)
from app.domains.teacher_assignment.repositories import (
    GroupTeacherAssignmentRepository,
    TeacherSubjectCapabilityRepository,
)
from app.domains.teacher_assignment.value_objects import AssignmentRole, CapabilityStatus
from app.domains.teachers.identifiers import TeacherId

# Cross-BC reference readers (read-only probes) — Teacher/Group/Subject
# authoritative aggregates. Parity: a missing or cross-tenant reference is a
# NOT_FOUND failure (no data leak). R13 — no new mappings, no name/code
# inference; the Group already carries its own validated subject/program/level.


def _fail_not_found(entity: str, entity_id: object) -> Failure:
    return Failure(code="NOT_FOUND", message=f"{entity} {entity_id} not found")


def _assignment_dto(a: GroupTeacherAssignment) -> GroupTeacherAssignmentDTO:
    return GroupTeacherAssignmentDTO(
        id=str(a.id),
        tenant_id=a.tenant_id,
        group_id=a.group_id,
        teacher_id=a.teacher_id,
        role=a.role,
        effective_from=a.effective_from,
        effective_to=a.effective_to,
        notes=a.notes,
        created_at=a.created_at,
        updated_at=a.updated_at,
        version=a.version,
    )


def _capability_dto(c: TeacherSubjectCapability) -> TeacherSubjectCapabilityDTO:
    return TeacherSubjectCapabilityDTO(
        id=str(c.id),
        tenant_id=c.tenant_id,
        teacher_id=c.teacher_id,
        subject_id=c.subject_id,
        effective_from=c.effective_from,
        effective_to=c.effective_to,
        status=c.status,
        verified_by=c.verified_by,
        created_at=c.created_at,
        updated_at=c.updated_at,
        version=c.version,
    )


def _parse_role(raw: str) -> AssignmentRole | Failure:
    try:
        return AssignmentRole(raw)
    except ValueError:
        return Failure(
            code="VALIDATION",
            message=f"Assignment role must be one of "
            f"{[r.value for r in AssignmentRole]}, got {raw!r}",
        )


def _parse_status(raw: str) -> CapabilityStatus | Failure:
    try:
        return CapabilityStatus(raw)
    except ValueError:
        return Failure(
            code="VALIDATION",
            message=f"Capability status must be one of "
            f"{[s.value for s in CapabilityStatus]}, got {raw!r}",
        )


class _ReferenceValidator:
    """Tenant-scoped cross-BC probes (R13/R14): teacher/group/subject must
    exist in the SAME tenant — otherwise NOT_FOUND (parity, no data leak)."""

    def __init__(self, teachers, groups, subjects) -> None:
        self._teachers = teachers
        self._groups = groups
        self._subjects = subjects

    def validate_teacher(self, tenant_id: str, teacher_id: str) -> Failure | None:
        teacher = self._teachers.get_by_id(TeacherId(teacher_id))
        if teacher is None or getattr(teacher, "tenant_id", None) != tenant_id:
            return _fail_not_found("Teacher", teacher_id)
        return None

    def validate_group(self, tenant_id: str, group_id: str) -> Failure | None:
        group = self._groups.get_by_id(GroupId(group_id))
        if group is None or getattr(group, "tenant_id", None) != tenant_id:
            return _fail_not_found("Group", group_id)
        return None

    def validate_subject(self, tenant_id: str, subject_id: str) -> Failure | None:
        subject = self._subjects.get_by_id(SubjectId(subject_id))
        if subject is None or getattr(subject, "tenant_id", None) != tenant_id:
            return _fail_not_found("Subject", subject_id)
        return None


class AssignGroupTeacherHandler(
    CommandHandler[AssignGroupTeacherCommand, Result[GroupTeacherAssignmentDTO, Failure]]
):
    """R2/R3/R12 — assign a Teacher to a Group (any role, interval). Enforces
    the single-active-PRIMARY rule (R12); CO_TEACHER/SUBSTITUTE may coexist."""

    def __init__(
        self,
        repository: GroupTeacherAssignmentRepository,
        uow: UnitOfWork,
        validator: _ReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._validator = validator

    def handle(self, command: AssignGroupTeacherCommand) -> Result[GroupTeacherAssignmentDTO, Failure]:
        failure = self._validator.validate_group(command.tenant_id, command.group_id)
        if failure is not None:
            return Result.failure(failure)
        failure = self._validator.validate_teacher(command.tenant_id, command.teacher_id)
        if failure is not None:
            return Result.failure(failure)
        role = _parse_role(command.role)
        if isinstance(role, Failure):
            return Result.failure(role)
        try:
            assignment = GroupTeacherAssignment.create(
                tenant_id=command.tenant_id,
                group_id=command.group_id,
                teacher_id=command.teacher_id,
                role=role,
                effective_from=command.effective_from,
                effective_to=command.effective_to,
                notes=command.notes,
            )
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))
        if role == AssignmentRole.PRIMARY:
            overlapping = self._repository.find_overlapping_primary(
                command.tenant_id,
                command.group_id,
                command.effective_from,
                command.effective_to,
            )
            if overlapping:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            "A PRIMARY teacher is already assigned to this group "
                            "for an overlapping period (single active PRIMARY rule)"
                        ),
                    )
                )
        self._repository.add(assignment)
        self._uow.commit()
        return Result.success(_assignment_dto(assignment))


class EndGroupTeacherAssignmentHandler(
    CommandHandler[EndGroupTeacherAssignmentCommand, Result[GroupTeacherAssignmentDTO, Failure]]
):
    """R4 — close an OPEN assignment interval (never rewrites history)."""

    def __init__(
        self,
        repository: GroupTeacherAssignmentRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(self, command: EndGroupTeacherAssignmentCommand) -> Result[GroupTeacherAssignmentDTO, Failure]:
        assignment = self._repository.get_by_id(GroupTeacherAssignmentId(command.assignment_id))
        if assignment is None:
            return Result.failure(_fail_not_found("GroupTeacherAssignment", command.assignment_id))
        try:
            assignment.close(command.effective_to)
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))
        self._repository.update(assignment)
        self._uow.commit()
        return Result.success(_assignment_dto(assignment))


class SetTeacherSubjectCapabilityHandler(
    CommandHandler[SetTeacherSubjectCapabilityCommand, Result[TeacherSubjectCapabilityDTO, Failure]]
):
    """R1 — record Teacher->Subject capability; interval-based, historical,
    no destructive overwrite (an overlapping capability must be closed first)."""

    def __init__(
        self,
        repository: TeacherSubjectCapabilityRepository,
        uow: UnitOfWork,
        validator: _ReferenceValidator,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._validator = validator

    def handle(self, command: SetTeacherSubjectCapabilityCommand) -> Result[TeacherSubjectCapabilityDTO, Failure]:
        failure = self._validator.validate_teacher(command.tenant_id, command.teacher_id)
        if failure is not None:
            return Result.failure(failure)
        failure = self._validator.validate_subject(command.tenant_id, command.subject_id)
        if failure is not None:
            return Result.failure(failure)
        status = _parse_status(command.status)
        if isinstance(status, Failure):
            return Result.failure(status)
        try:
            capability = TeacherSubjectCapability.create(
                tenant_id=command.tenant_id,
                teacher_id=command.teacher_id,
                subject_id=command.subject_id,
                effective_from=command.effective_from,
                effective_to=command.effective_to,
                status=status,
                verified_by=command.verified_by,
            )
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))
        overlapping = self._repository.find_overlapping(
            command.tenant_id,
            command.teacher_id,
            command.subject_id,
            command.effective_from,
            command.effective_to,
        )
        if overlapping:
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        "An overlapping capability already exists for this "
                        "teacher and subject — close it before reassigning"
                    ),
                )
            )
        self._repository.add(capability)
        self._uow.commit()
        return Result.success(_capability_dto(capability))


class EndTeacherSubjectCapabilityHandler(
    CommandHandler[EndTeacherSubjectCapabilityCommand, Result[TeacherSubjectCapabilityDTO, Failure]]
):
    """R1/R4 — close an OPEN capability interval (historical preservation)."""

    def __init__(
        self,
        repository: TeacherSubjectCapabilityRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(self, command: EndTeacherSubjectCapabilityCommand) -> Result[TeacherSubjectCapabilityDTO, Failure]:
        capability = self._repository.get_by_id(TeacherSubjectCapabilityId(command.capability_id))
        if capability is None:
            return Result.failure(_fail_not_found("TeacherSubjectCapability", command.capability_id))
        try:
            capability.close(command.effective_to)
        except ValueError as e:
            return Result.failure(Failure(code="VALIDATION", message=str(e)))
        self._repository.update(capability)
        self._uow.commit()
        return Result.success(_capability_dto(capability))


class ListGroupAssignmentsHandler(
    QueryHandler[ListGroupAssignmentsQuery, Result[list[GroupTeacherAssignmentDTO], Failure]]
):
    def __init__(self, repository: GroupTeacherAssignmentRepository) -> None:
        self._repository = repository

    def handle(self, query: ListGroupAssignmentsQuery) -> Result[list[GroupTeacherAssignmentDTO], Failure]:
        if query.group_id is not None:
            items = self._repository.list_by_group(query.tenant_id, query.group_id)
        elif query.teacher_id is not None:
            items = self._repository.list_by_teacher(query.tenant_id, query.teacher_id)
        else:
            items = self._repository.list_by_tenant(query.tenant_id)
        return Result.success([_assignment_dto(a) for a in items])


class ListTeacherCapabilitiesHandler(
    QueryHandler[ListTeacherCapabilitiesQuery, Result[list[TeacherSubjectCapabilityDTO], Failure]]
):
    def __init__(self, repository: TeacherSubjectCapabilityRepository) -> None:
        self._repository = repository

    def handle(self, query: ListTeacherCapabilitiesQuery) -> Result[list[TeacherSubjectCapabilityDTO], Failure]:
        if query.teacher_id is not None:
            items = self._repository.list_by_teacher(query.tenant_id, query.teacher_id)
        else:
            items = self._repository.list_by_tenant(query.tenant_id)
        return Result.success([_capability_dto(c) for c in items])


__all__ = [
    "AssignGroupTeacherHandler",
    "EndGroupTeacherAssignmentHandler",
    "SetTeacherSubjectCapabilityHandler",
    "EndTeacherSubjectCapabilityHandler",
    "ListGroupAssignmentsHandler",
    "ListTeacherCapabilitiesHandler",
    "_ReferenceValidator",
]
