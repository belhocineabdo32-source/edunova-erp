"""Attendance API — Attendance bounded context (BCMP-005, ADR-032).

Replaces the legacy service-backed router (legacy ``AttendanceService``
retained additively for the legacy model; URL/schema/permission/error
surface preserved verbatim per ADR-032 §5/§10 — OpenAPI stays 61 paths).

Follows the ratified patterns:
  * every endpoint is permission-gated (``attendance.view/create/record``)
  * every repository is tenant-scoped (ADR-028 §9 / ADR-027) — cross-tenant
    access yields 403 (ownership probe), never data
  * error mapping: NOT_FOUND->404 (enrollment/session/group parity),
    CONFLICT->409 (duplicate record + enrollment-not-ACTIVE parity),
    INVALID_STATE->422 (enrollment↔session group mismatch parity),
    VALIDATION->400
  * lifecycle: production reality only (ADR-032 §5) — single-status
    records, NO states, NO transitions; commands exactly the legacy surface
    (CreateLearningSession, RecordAttendance) + 2 queries
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.attendance.commands import (
    CreateLearningSessionCommand,
    RecordAttendanceCommand,
)
from app.application.attendance.dtos import (
    AttendanceRecordDTO,
    LearningSessionDTO,
)
from app.application.attendance.handlers import (
    CreateLearningSessionHandler,
    ListEnrollmentAttendanceHandler,
    ListLearningSessionsHandler,
    RecordAttendanceHandler,
    _AttendanceRecordValidator,
    _LearningSessionReferenceValidator,
)
from app.application.attendance.queries import (
    ListEnrollmentAttendanceQuery,
    ListLearningSessionsQuery,
)
from app.db.session import get_db
from app.domains.attendance.value_objects.attendance_status import AttendanceStatus
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.attendance.attendance_record_repository import (
    SqlAlchemyAttendanceRecordRepository,
)
from app.infrastructure.persistence.attendance.learning_session_repository import (
    SqlAlchemyLearningSessionRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.attendance import AttendanceStatus as LegacyAttendanceStatus
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.group_repository import GroupRepository
from app.schemas.attendance import (
    AttendanceRecordCreate,
    AttendanceResponse,
    LearningSessionCreate,
    LearningSessionResponse,
)

router = APIRouter(tags=["Attendance"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------

def _to_session_response(dto: LearningSessionDTO) -> LearningSessionResponse:
    """Legacy schema boundary (ADR-032 §10 — legacy
    ``app/schemas/attendance.py`` preserved verbatim; ``school_id`` mirrors
    ``tenant_id`` — zero translation; no version exposed)."""
    return LearningSessionResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        group_id=dto.group_id,
        starts_at=dto.starts_at,
        duration_minutes=dto.duration_minutes,
        room=dto.room,
        lesson=dto.lesson,
        homework=dto.homework,
        notes=dto.notes,
        created_at=dto.created_at or datetime.now(),
        updated_at=dto.updated_at or datetime.now(),
    )


def _to_attendance_response(dto: AttendanceRecordDTO) -> AttendanceResponse:
    """Legacy schema boundary — the only value-level mapping in the whole
    catalog: PG enum name-token (PRESENT) ↔ legacy API serialization
    (``present``) at the schema boundary (ADR-032 §10)."""
    return AttendanceResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        enrollment_id=dto.enrollment_id,
        session_id=dto.session_id,
        status=LegacyAttendanceStatus[dto.status.name],
        notes=dto.notes,
        recorded_at=dto.recorded_at or datetime.now(),
    )


def _session_repo(db: Session, tenant_id: str) -> SqlAlchemyLearningSessionRepository:
    return SqlAlchemyLearningSessionRepository(db, tenant_id=tenant_id)


def _attendance_repo(
    db: Session, tenant_id: str
) -> SqlAlchemyAttendanceRecordRepository:
    return SqlAlchemyAttendanceRecordRepository(db, tenant_id=tenant_id)


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (
        (error.message if error is not None else "Operation failed")
        or "Operation failed"
    )
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "INVALID_STATE":
        # Legacy ATTENDANCE_ENROLLMENT_MISMATCH parity → 422.
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail,
        )
    if code == "CONFLICT":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail,
    )


def _run_command(handler, command) -> Any:
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if result.is_failure:
        raise _fail(result)
    dto = result.unwrap()
    return dto


def _run_query(handler, query):
    result = handler.handle(query)
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe_enrollment_owned(db: Session, enrollment_id: str, tenant_id: str) -> None:
    """ID-008A F4 pattern (BCMP-003/004 precedent): cross-tenant access to an
    enrollment (Enrollment BC — frozen reader, ADR-032 §6) is 403, never
    404; a missing enrollment stays 404 (legacy parity)."""
    enrollment = EnrollmentRepository(db).get_by_id(enrollment_id)
    if enrollment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found",
        )
    if enrollment.school_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this enrollment")


# ---------------------------------------------------------------------------
# Endpoints — legacy surface preserved verbatim (4; OpenAPI stays 61)
# ---------------------------------------------------------------------------

@router.get("/sessions", response_model=list[LearningSessionResponse])
def list_sessions(
    current_user: ICurrentUser = Depends(require_permission("attendance.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100, description="Pilot pagination: max rows (ADR-043)"),
    offset: int = Query(default=0, ge=0, description="Pilot pagination: row offset (ADR-043)"),
):
    dtos = _run_query(
        ListLearningSessionsHandler(_session_repo(db, tenant_id)),
        ListLearningSessionsQuery(tenant_id=tenant_id),
    )
    return [_to_session_response(d) for d in dtos[offset : offset + limit]]


@router.post(
    "/sessions",
    response_model=LearningSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    data: LearningSessionCreate,
    current_user: ICurrentUser = Depends(require_permission("attendance.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _session_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    validator = _LearningSessionReferenceValidator(GroupRepository(db))
    return _to_session_response(
        _run_command(
            CreateLearningSessionHandler(repo, uow, publisher, validator),
            CreateLearningSessionCommand(
                tenant_id=tenant_id,
                group_id=data.group_id,
                starts_at=data.starts_at,
                duration_minutes=data.duration_minutes,
                room=data.room,
                lesson=data.lesson,
                homework=data.homework,
                notes=data.notes,
            ),
        )
    )


@router.post(
    "/attendance",
    response_model=AttendanceResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_attendance(
    data: AttendanceRecordCreate,
    current_user: ICurrentUser = Depends(require_permission("attendance.record")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _attendance_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    validator = _AttendanceRecordValidator(
        EnrollmentRepository(db), _session_repo(db, tenant_id), repo
    )
    return _to_attendance_response(
        _run_command(
            RecordAttendanceHandler(repo, uow, publisher, validator),
            RecordAttendanceCommand(
                tenant_id=tenant_id,
                enrollment_id=data.enrollment_id,
                session_id=data.session_id,
                status=AttendanceStatus(data.status.name),
                notes=data.notes,
                recorded_by=current_user.user_id.value
                if current_user.user_id is not None
                else None,
            ),
        )
    )


@router.get(
    "/enrollments/{enrollment_id}/attendance", response_model=list[AttendanceResponse]
)
def list_enrollment_attendance(
    enrollment_id: str,
    current_user: ICurrentUser = Depends(require_permission("attendance.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_enrollment_owned(db, enrollment_id, tenant_id)
    repo = _attendance_repo(db, tenant_id)
    dtos = _run_query(
        ListEnrollmentAttendanceHandler(repo, EnrollmentRepository(db)),
        ListEnrollmentAttendanceQuery(
            tenant_id=tenant_id, enrollment_id=enrollment_id
        ),
    )
    return [_to_attendance_response(d) for d in dtos]
