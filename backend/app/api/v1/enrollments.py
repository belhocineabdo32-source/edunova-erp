"""Enrollments API — Enrollment bounded context (BCMP-002, ADR-029).

Replaces the legacy service-backed router (zero-consumer legacy artifacts:
``app/services/enrollment_service.py``, ``app/schemas/enrollment.py`` were
removed). Follows the ratified ID-008A/BCMP-001 patterns:
  * every endpoint is permission-gated (``enrollments.view/create/update``)
  * every repository is tenant-scoped (ADR-028 §9; ID-008A F4) — cross-tenant
    access yields 403 (ownership probe), never data
  * optimistic concurrency via version (ConcurrencyToken) -> 409 on clash
  * error mapping: NOT_FOUND->404, INVALID_STATE/CONFLICT->409, VALIDATION->422
  * ADR-029 §7.4: cancel on ACTIVE dispatches Withdraw; status vocabulary is
    the canonical DDD 11-state lifecycle
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.api.v1.identity.schemas import ErrorResponse
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.group_repository import GroupRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.subject_repository import SubjectRepository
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
from app.application.enrollment.handlers import (
    _EnrollmentReferenceValidator,
    ActivateEnrollmentHandler,
    AssignGroupEnrollmentHandler,
    CancelEnrollmentHandler,
    CompleteEnrollmentHandler,
    CreateEnrollmentHandler,
    FailEnrollmentHandler,
    GetEnrollmentByIdHandler,
    ListEnrollmentsPageHandler,
    PauseEnrollmentHandler,
    PromoteEnrollmentHandler,
    ResumeEnrollmentHandler,
    TransferEnrollmentCommandHandler,
    WithdrawEnrollmentHandler,
)
from app.application.enrollment.queries import (
    GetEnrollmentByIdQuery,
    ListEnrollmentsPageQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.db.session import get_db
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import EnrollmentId
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.enrollment.enrollment_repository import (
    SqlAlchemyEnrollmentRepository,
)
from app.infrastructure.persistence.identifier.identifier_sequence_repository import (
    IdentifierSequenceRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.application.identifier.sequence_service import IdentifierSequenceService

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])

_INITIAL_STATUSES = tuple(sorted(EnrollmentStatus.INITIAL_STATES))


# ---------------------------------------------------------------------------
# Request/response schemas
# ---------------------------------------------------------------------------

class EnrollmentCreate(BaseModel):
    student_id: str = Field(min_length=1, max_length=36)
    subject_id: str = Field(min_length=1, max_length=36)
    # D2 optional academic depth — omitted/NULL means the real structure has
    # no Program/Level; no placeholder is accepted or invented.
    program_id: str | None = Field(default=None, max_length=36)
    level_id: str | None = Field(default=None, max_length=36)
    level_code: str | None = Field(default=None, max_length=20)
    level_name: str | None = Field(default=None, max_length=255)
    group_id: str | None = Field(default=None, max_length=36)
    initial_status: str = Field(default="PENDING", pattern="^(PENDING|WAITING_PLACEMENT|WAITING_PAYMENT)$")


class GroupAssignmentCreate(BaseModel):
    group_id: str = Field(min_length=1, max_length=36)


class PromoteEnrollmentRequest(BaseModel):
    next_level_code: str = Field(min_length=1, max_length=20)
    next_level_name: str = Field(default="", max_length=255)


class WithdrawEnrollmentRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class EnrollmentResponse(BaseModel):
    """Canonical DDD surface; keeps legacy alias fields (``school_id``,
    ``current_group_id``) for API compatibility (ADR-028 §14)."""

    id: str
    school_id: str
    tenant_id: str
    student_id: str
    subject_id: str
    # D2 optional academic depth.
    program_id: str | None
    level_id: str | None
    group_id: str | None
    current_group_id: str | None
    level_code: str
    level_name: str
    # RATIFIED identifier system — ENR-YYYY-NNNNNN (additive; nullable for
    # historical records read from storage).
    enrollment_number: str | None = None
    status: str
    version: int
    created_at: datetime | None = None
    updated_at: datetime | None = None


def _to_response(dto: EnrollmentDTO) -> EnrollmentResponse:
    return EnrollmentResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        tenant_id=dto.tenant_id,
        student_id=dto.student_id,
        subject_id=dto.subject_id,
        program_id=dto.program_id,
        level_id=dto.level_id,
        group_id=dto.group_id,
        current_group_id=dto.group_id,
        level_code=dto.level_code,
        level_name=dto.level_name,
        enrollment_number=dto.enrollment_number,
        status=dto.status,
        version=dto.version,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


# ---------------------------------------------------------------------------
# DI + adapters (ADR-028: application adapter — never in app/domains/)
# ---------------------------------------------------------------------------

def _repo(db: Session, tenant_id: str) -> SqlAlchemyEnrollmentRepository:
    return SqlAlchemyEnrollmentRepository(db, tenant_id=tenant_id)


def _enrollment_validator(db: Session) -> _EnrollmentReferenceValidator:
    """ACADEMIC-01 — academic-context validator (legacy read-only repos,
    same wiring as ``app.api.v1.groups._validator``)."""
    return _EnrollmentReferenceValidator(
        StudentRepository(db),
        SubjectRepository(db),
        ProgramRepository(db),
        LevelRepository(db),
        CurriculumRepository(db),
        GroupRepository(db),
    )


def _probe_owned(db: Session, enrollment_id: str, tenant_id: str) -> None:
    """ID-008A F4 pattern: cross-tenant access is 403, not 404."""
    if _repo(db, tenant_id).exists_by_id(EnrollmentId(enrollment_id)):
        return
    probe = SqlAlchemyEnrollmentRepository(db)
    if probe.exists_by_id(EnrollmentId(enrollment_id)):
        raise ForbiddenHTTP("You do not have access to this enrollment")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found",
    )


def _structured_error(code: str, message: str) -> dict:
    """Platform-compatible error envelope (identity/exceptions.py parity) so
    the frontend surfaces ``detail.message`` instead of 'Request failed (N)'
    (ACADEMIC-01 P0-4)."""
    return ErrorResponse(code=code, message=message, details=None).model_dump()


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    message = (error.message if error is not None else "Operation failed") or "Operation failed"
    if code == "NOT_FOUND":
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=_structured_error(code, message),
        )
    if code == "INVALID_STATE":
        # Legacy parity: activate-without-group was 422 (GroupRequired).
        if "group must be assigned" in message:
            return HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=_structured_error(code, message),
            )
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=_structured_error(code, message),
        )
    if code == "CONFLICT":
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=_structured_error(code, message),
        )
    if code == "VALIDATION":
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_structured_error(code, message),
        )
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=_structured_error(code, message),
    )


def _run_command(handler, command) -> EnrollmentResponse:
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=_structured_error("CONFLICT", str(exc)),
        ) from exc
    if result.is_failure:
        raise _fail(result)
    return _to_response(result.unwrap())


def _run_query(handler, query):
    result = handler.handle(query)
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("", response_model=list[EnrollmentResponse])
def list_enrollments(
    status_filter: str | None = Query(default=None, alias="status"),
    student_id: str | None = None,
    group_id: str | None = Query(
        default=None,
        description=(
            "ACT-10: optional group roster filter - the enrollments whose "
            "CURRENT group is this group. Membership a later assignment "
            "closed is history and is never part of a roster."
        ),
    ),
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
        description="Pilot pagination: max rows (ADR-043)",
    ),
    offset: int = Query(
        default=0,
        ge=0,
        description="Pilot pagination: row offset (ADR-043)",
    ),
    current_user=Depends(require_permission("enrollments.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """List enrollments for the active tenant.

    The filters are alternatives, not a conjunction - the shipped contract of
    this route resolves the first one supplied, in the order ``group_id``,
    ``status``, ``student_id``. Omitting all three returns every enrollment in
    the tenant, exactly as before (ACT-10 leaves the unfiltered contract
    untouched).

    ``group_id`` (ACT-10 / E-5) makes a roster one bounded query instead of a
    client scan over every enrollment. It narrows the result and never widens
    tenant scope, which stays enforced by the repository (ID-008A F4): a group
    id from another tenant matches nothing rather than confirming the group
    exists. A roster length is not a capacity or occupancy figure - group
    capacity and demand thresholds are NOT_DECIDED (G-2, G-7).

    CAP-02: ``limit``/``offset`` reach the database as ``LIMIT``/``OFFSET``,
    applied AFTER the resolved filter, so the tenant-wide collection is never
    materialized to be sliced afterwards. The response stays the same bare
    list - no envelope, no total count (none was ever exposed here).
    """
    repo = _repo(db, tenant_id)
    if status_filter is not None and status_filter not in EnrollmentStatus.valid_statuses():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid status: {status_filter}",
        )
    if group_id is not None:
        query = ListEnrollmentsPageQuery(group_id=group_id, limit=limit, offset=offset)
    elif status_filter is not None:
        query = ListEnrollmentsPageQuery(
            status=status_filter, limit=limit, offset=offset
        )
    elif student_id is not None:
        query = ListEnrollmentsPageQuery(
            student_id=student_id, limit=limit, offset=offset
        )
    else:
        query = ListEnrollmentsPageQuery(limit=limit, offset=offset)
    result = _run_query(ListEnrollmentsPageHandler(repo), query)
    return [_to_response(dto) for dto in result]


@router.post("", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED)
def create_enrollment(
    data: EnrollmentCreate,
    current_user=Depends(require_permission("enrollments.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    # RATIFIED identifier system: ENR-YYYY-NNNNNN generated inside the
    # create operation, in the same transaction as the row insert.
    enrollment_number = IdentifierSequenceService(
        IdentifierSequenceRepository(db)
    ).next_enrollment_number(tenant_id)
    return _run_command(
        CreateEnrollmentHandler(
            repo, uow, publisher, _enrollment_validator(db),
        ),
        CreateEnrollmentCommand(
            student_id=data.student_id,
            subject_id=data.subject_id,
            program_id=data.program_id,
            level_id=data.level_id,
            level_code=data.level_code or "",
            level_name=data.level_name or "",
            tenant_id=tenant_id,
            group_id=data.group_id,
            initial_status=data.initial_status,
            enrollment_number=enrollment_number,
        ),
    )


@router.get("/{enrollment_id}", response_model=EnrollmentResponse)
def get_enrollment(
    enrollment_id: str,
    current_user=Depends(require_permission("enrollments.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    dto = _run_query(
        GetEnrollmentByIdHandler(_repo(db, tenant_id)),
        GetEnrollmentByIdQuery(EnrollmentId(enrollment_id)),
    )
    return _to_response(dto)


def _command_context(db: Session, tenant_id: str):
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return repo, uow, publisher


@router.post("/{enrollment_id}/assign-group", response_model=EnrollmentResponse)
def assign_group(
    enrollment_id: str,
    data: GroupAssignmentCreate,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    return _run_command(
        AssignGroupEnrollmentHandler(
            repo, uow, publisher, _enrollment_validator(db),
        ),
        AssignGroupEnrollmentCommand(EnrollmentId(enrollment_id), data.group_id),
    )


@router.post("/{enrollment_id}/transfer-group", response_model=EnrollmentResponse)
def transfer_group(
    enrollment_id: str,
    data: GroupAssignmentCreate,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    return _run_command(
        TransferEnrollmentCommandHandler(
            repo, uow, publisher, _enrollment_validator(db),
        ),
        TransferEnrollmentCommand(EnrollmentId(enrollment_id), data.group_id),
    )


@router.post("/{enrollment_id}/activate", response_model=EnrollmentResponse)
def activate_enrollment(
    enrollment_id: str,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    return _run_command(
        ActivateEnrollmentHandler(repo, uow, publisher),
        ActivateEnrollmentCommand(EnrollmentId(enrollment_id)),
    )


@router.post("/{enrollment_id}/pause", response_model=EnrollmentResponse)
def pause_enrollment(
    enrollment_id: str,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    return _run_command(
        PauseEnrollmentHandler(repo, uow, publisher),
        PauseEnrollmentCommand(EnrollmentId(enrollment_id)),
    )


@router.post("/{enrollment_id}/resume", response_model=EnrollmentResponse)
def resume_enrollment(
    enrollment_id: str,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    return _run_command(
        ResumeEnrollmentHandler(repo, uow, publisher),
        ResumeEnrollmentCommand(EnrollmentId(enrollment_id)),
    )


@router.post("/{enrollment_id}/promote", response_model=EnrollmentResponse)
def promote_enrollment(
    enrollment_id: str,
    data: PromoteEnrollmentRequest,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    return _run_command(
        PromoteEnrollmentHandler(repo, uow, publisher),
        PromoteEnrollmentCommand(
            EnrollmentId(enrollment_id),
            next_level_code=data.next_level_code,
            next_level_name=data.next_level_name,
        ),
    )


@router.post("/{enrollment_id}/withdraw", response_model=EnrollmentResponse)
def withdraw_enrollment(
    enrollment_id: str,
    data: WithdrawEnrollmentRequest,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    return _run_command(
        WithdrawEnrollmentHandler(repo, uow, publisher),
        WithdrawEnrollmentCommand(EnrollmentId(enrollment_id), data.reason or ""),
    )


@router.post("/{enrollment_id}/fail", response_model=EnrollmentResponse)
def fail_enrollment(
    enrollment_id: str,
    data: WithdrawEnrollmentRequest,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    return _run_command(
        FailEnrollmentHandler(repo, uow, publisher),
        FailEnrollmentCommand(EnrollmentId(enrollment_id), data.reason or ""),
    )


@router.post("/{enrollment_id}/complete", response_model=EnrollmentResponse)
def complete_enrollment(
    enrollment_id: str,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    return _run_command(
        CompleteEnrollmentHandler(repo, uow, publisher),
        CompleteEnrollmentCommand(EnrollmentId(enrollment_id)),
    )


@router.post("/{enrollment_id}/cancel", response_model=EnrollmentResponse)
def cancel_enrollment(
    enrollment_id: str,
    data: WithdrawEnrollmentRequest,
    current_user=Depends(require_permission("enrollments.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-029 §7.4: cancel on ACTIVE dispatches Withdraw (accepted
    equivalence); otherwise the regular cancel transition applies."""
    _probe_owned(db, enrollment_id, tenant_id)
    repo, uow, publisher = _command_context(db, tenant_id)
    enrollment = repo.get_by_id(EnrollmentId(enrollment_id))
    if enrollment is None:  # pragma: no cover — probe guarantees existence
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found",
        )
    if enrollment.status == EnrollmentStatus.ACTIVE:
        return _run_command(
            WithdrawEnrollmentHandler(repo, uow, publisher),
            WithdrawEnrollmentCommand(
                EnrollmentId(enrollment_id), data.reason or "",
            ),
        )
    return _run_command(
        CancelEnrollmentHandler(repo, uow, publisher),
        CancelEnrollmentCommand(EnrollmentId(enrollment_id), data.reason or ""),
    )
