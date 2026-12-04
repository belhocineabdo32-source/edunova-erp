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
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.attendance.commands import (
    AttendanceEntry,
    CreateLearningSessionCommand,
    RecordAttendanceBatchCommand,
    RecordAttendanceCommand,
)
from app.application.attendance.dtos import (
    AttendanceRecordDTO,
    LearningSessionDTO,
)
from app.application.attendance.handlers import (
    CreateLearningSessionHandler,
    ListEnrollmentAttendanceHandler,
    ListLearningSessionsPageHandler,
    RecordAttendanceBatchHandler,
    RecordAttendanceHandler,
    _AttendanceRecordValidator,
    _LearningSessionReferenceValidator,
)
from app.application.attendance.queries import (
    ListEnrollmentAttendanceQuery,
    ListLearningSessionsPageQuery,
)
from app.db.session import get_db
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.domains.attendance.identifiers import LearningSessionId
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
    AttendanceRosterCreate,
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


def _probe_session_owned(db: Session, session_id: str, tenant_id: str) -> None:
    """ACT-12 - ownership probe for the session path parameter, matching the
    enrollment probe above (ID-008A F4): cross-tenant is 403, missing is 404.
    The single-record route takes the session in the BODY and answers 404 for
    both; that surface is unchanged."""
    if _session_repo(db, tenant_id).get_by_id(LearningSessionId(session_id)) is not None:
        return
    if SqlAlchemyLearningSessionRepository(db).get_by_id(
        LearningSessionId(session_id)
    ) is not None:
        raise ForbiddenHTTP("You do not have access to this learning session")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="LearningSession not found",
    )


# ---------------------------------------------------------------------------
# Endpoints — the 4 legacy routes preserved verbatim, plus the ACT-12 bulk
# roster save (additive; no legacy route changed)
# ---------------------------------------------------------------------------

@router.get("/sessions", response_model=list[LearningSessionResponse])
def list_sessions(
    current_user: ICurrentUser = Depends(require_permission("attendance.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100, description="Pilot pagination: max rows (ADR-043)"),
    offset: int = Query(default=0, ge=0, description="Pilot pagination: row offset (ADR-043)"),
):
    """List the active tenant's learning sessions, ``starts_at`` desc.

    CAP-02: ``limit``/``offset`` are unchanged on the wire (same names, same
    bounds, same ADR-043 defaults) but now reach the database as
    ``LIMIT``/``OFFSET`` instead of slicing an unbounded tenant read in Python.
    The response stays the same bare list — no envelope, no total count (none
    was ever exposed here). No scheduling, recurrence or attendance behaviour
    changes.
    """
    dtos = _run_query(
        ListLearningSessionsPageHandler(_session_repo(db, tenant_id)),
        ListLearningSessionsPageQuery(
            tenant_id=tenant_id, limit=limit, offset=offset
        ),
    )
    return [_to_session_response(d) for d in dtos]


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
            CreateLearningSessionHandler(repo, uow, publisher, DomainEventDispatcher(), validator),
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
            RecordAttendanceHandler(repo, uow, publisher, DomainEventDispatcher(), validator),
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


@router.post(
    "/sessions/{session_id}/attendance",
    response_model=list[AttendanceResponse],
    status_code=status.HTTP_201_CREATED,
)
def record_session_attendance(
    session_id: str,
    data: AttendanceRosterCreate,
    current_user: ICurrentUser = Depends(require_permission("attendance.record")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ACT-12 (A-6) - record the roster of ONE session atomically.

    All-or-nothing: the whole roster is written in a single unit of work, so a
    register is never half-recorded. A failure anywhere - a refused invariant,
    a repeated enrollment, or a constraint firing under a concurrent writer -
    leaves ZERO rows written, and the message names the entry that failed.

    This adds no rule. Every entry is admitted or refused by the same six
    invariants as ``POST /attendance`` (ADR-032 4.4), in payload order, with
    the same codes: missing enrollment/session 404, non-ACTIVE enrollment 409,
    enrollment-session group mismatch 422, future session 422, already
    recorded 409. The session is the path parameter, so attendance stays
    anchored to sessions (A-2) and a batch cannot span them.

    An entry that is already recorded is a CONFLICT - never an update.
    Attendance corrections are rejected vocabulary (A-3, OUT_OF_SCOPE under
    ADR-032); a bulk route that overwrote a recorded value would implement
    them under another name. The per-record route stays for compatibility, and
    the gate is unchanged: ``attendance.record``, so Teacher is still refused
    (A-1).
    """
    _probe_session_owned(db, session_id, tenant_id)
    repo = _attendance_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    validator = _AttendanceRecordValidator(
        EnrollmentRepository(db), _session_repo(db, tenant_id), repo
    )
    try:
        dtos = _run_command(
            RecordAttendanceBatchHandler(repo, uow, publisher, DomainEventDispatcher(), validator),
            RecordAttendanceBatchCommand(
                tenant_id=tenant_id,
                session_id=session_id,
                entries=tuple(
                    AttendanceEntry(
                        enrollment_id=entry.enrollment_id,
                        status=AttendanceStatus(entry.status.name),
                        notes=entry.notes,
                    )
                    for entry in data.entries
                ),
                recorded_by=current_user.user_id.value
                if current_user.user_id is not None
                else None,
            ),
        )
    except IntegrityError as exc:
        # The unique index is the second half of the dual enforcement: if it
        # fires, the roster was already recorded by a concurrent writer. The
        # handler has rolled back, so nothing was written - report the same
        # 409 the application-level probe would have.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Attendance for this session was recorded by another user; "
                "no attendance was saved"
            ),
        ) from exc
    return [_to_attendance_response(d) for d in dtos]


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
