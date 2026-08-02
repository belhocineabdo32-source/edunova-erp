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
    ActivateEnrollmentHandler,
    AssignGroupEnrollmentHandler,
    CancelEnrollmentHandler,
    CompleteEnrollmentHandler,
    CreateEnrollmentHandler,
    FailEnrollmentHandler,
    GetEnrollmentByIdHandler,
    ListEnrollmentsByStatusHandler,
    ListEnrollmentsByStudentHandler,
    ListEnrollmentsHandler,
    PauseEnrollmentHandler,
    PromoteEnrollmentHandler,
    ResumeEnrollmentHandler,
    TransferEnrollmentCommandHandler,
    WithdrawEnrollmentHandler,
)
from app.application.enrollment.queries import (
    GetEnrollmentByIdQuery,
    ListEnrollmentsByStatusQuery,
    ListEnrollmentsByStudentQuery,
    ListEnrollmentsQuery,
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
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])

_INITIAL_STATUSES = tuple(sorted(EnrollmentStatus.INITIAL_STATES))


# ---------------------------------------------------------------------------
# Request/response schemas
# ---------------------------------------------------------------------------

class EnrollmentCreate(BaseModel):
    student_id: str = Field(min_length=1, max_length=36)
    subject_id: str = Field(min_length=1, max_length=36)
    program_id: str = Field(min_length=1, max_length=36)
    level_id: str = Field(min_length=1, max_length=36)
    level_code: str = Field(min_length=1, max_length=20)
    level_name: str = Field(default="", max_length=255)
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
    program_id: str
    level_id: str
    group_id: str | None
    current_group_id: str | None
    level_code: str
    level_name: str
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


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (error.message if error is not None else "Operation failed") or "Operation failed"
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "INVALID_STATE":
        # Legacy parity: activate-without-group was 422 (GroupRequired).
        if "group must be assigned" in detail:
            return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "CONFLICT":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail,
    )


def _run_command(handler, command) -> EnrollmentResponse:
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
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
    current_user=Depends(require_permission("enrollments.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _repo(db, tenant_id)
    if status_filter is not None:
        if status_filter not in EnrollmentStatus.valid_statuses():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid status: {status_filter}",
            )
        result = _run_query(
            ListEnrollmentsByStatusHandler(repo),
            ListEnrollmentsByStatusQuery(status_filter),
        )
    elif student_id is not None:
        result = _run_query(
            ListEnrollmentsByStudentHandler(repo),
            ListEnrollmentsByStudentQuery(student_id),
        )
    else:
        result = _run_query(ListEnrollmentsHandler(repo), ListEnrollmentsQuery())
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
    return _run_command(
        CreateEnrollmentHandler(repo, uow, publisher),
        CreateEnrollmentCommand(
            student_id=data.student_id,
            subject_id=data.subject_id,
            program_id=data.program_id,
            level_id=data.level_id,
            level_code=data.level_code,
            level_name=data.level_name,
            tenant_id=tenant_id,
            group_id=data.group_id,
            initial_status=data.initial_status,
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
        AssignGroupEnrollmentHandler(repo, uow, publisher),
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
        TransferEnrollmentCommandHandler(repo, uow, publisher),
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
