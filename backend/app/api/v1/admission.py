"""Admission API — Admission bounded context (BCMP-006, ADR-033).

Greenfield router (the island's fictional ``/api/v1/admission`` pipeline
had NO production runtime counterpart — Discovery §4; nothing to bridge;
ACL: NO — D1, ADR-033 §12). Adds 6 ratified endpoints:

  GET  /admission-requests              (admission.view)
  POST /admission-requests              (admission.create)
  GET  /admission-requests/{id}         (admission.view  + ownership probe)
  POST /admission-requests/{id}/cancel  (admission.cancel)
  POST /admission-requests/{id}/enroll  (admission.enroll — ADR-033 §8
                                         confirmation intake)
  POST /admission-requests/{id}/notes   (admission.create)

Patterns (attendance/BCMP-005 precedent):
  * every endpoint permission-gated (``admission.view/create/cancel/
    enroll`` — ADR-033 §6)
  * tenant-scoped repositories (ADR-028 §9 / ADR-027) + ownership probes:
    cross-tenant request access is 403 (ID-008A), never 404, never data
  * error mapping: NOT_FOUND->404 (request/program/level/student/enrollment
    parity), INVALID_STATE->422 (level↔program parity, enrollment
    program/level/student mismatch), VALIDATION->400, CONFLICT->409
  * lifecycle: NEW -> ENROLLED (terminal, ONLY on confirmed enrollment
    intake) | NEW -> CANCELLED (terminal) — ADR-033 §7 only
  * ``school_id`` mirrors ``tenant_id`` in responses (zero translation,
    ADR-027); the ConcurrencyToken ``version`` is never exposed (ADR-028
    P4); ``created_by``/``enrolled_by``/``cancelled_by`` are the ambient
    ICurrentUser identity (capture-only)
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.admission.commands import (
    AddAdmissionNoteCommand,
    CancelAdmissionRequestCommand,
    CreateAdmissionRequestCommand,
    RequestEnrollmentCommand,
)
from app.application.admission.dtos import (
    AdmissionNoteDTO,
    AdmissionRequestDTO,
)
from app.application.admission.handlers import (
    AddAdmissionNoteHandler,
    CancelAdmissionRequestHandler,
    CreateAdmissionRequestHandler,
    GetAdmissionRequestByIdHandler,
    ListAdmissionRequestsHandler,
    RequestEnrollmentHandler,
    _AdmissionReferenceValidator,
)
from app.application.admission.queries import (
    GetAdmissionRequestByIdQuery,
    ListAdmissionRequestsQuery,
)
from app.db.session import get_db
from app.domains.admission.identifiers import AdmissionRequestId
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.admission.admission_note_repository import (
    SqlAlchemyAdmissionNoteRepository,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.admission import (
    AdmissionNoteCreate,
    AdmissionNoteResponse,
    AdmissionRequestCreate,
    AdmissionRequestResponse,
    EnrollmentConfirmationCreate,
)

router = APIRouter(tags=["Admission"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------


def _to_request_response(dto: AdmissionRequestDTO) -> AdmissionRequestResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027 zero
    translation); status serializes the ``admissionstatus`` name-token
    verbatim; no version exposed (ADR-028 P4)."""
    return AdmissionRequestResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        first_name=dto.first_name,
        last_name=dto.last_name,
        program_id=dto.program_id,
        level_id=dto.level_id,
        status=dto.status.value,
        email=dto.email,
        phone=dto.phone,
        guardian_name=dto.guardian_name,
        guardian_phone=dto.guardian_phone,
        student_id=dto.student_id,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _to_note_response(dto: AdmissionNoteDTO) -> AdmissionNoteResponse:
    return AdmissionNoteResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        admission_request_id=dto.admission_request_id,
        content=dto.content,
        created_by=dto.created_by,
        created_at=dto.created_at,
    )


def _request_repo(db: Session, tenant_id: str) -> SqlAlchemyAdmissionRequestRepository:
    return SqlAlchemyAdmissionRequestRepository(db, tenant_id=tenant_id)


def _note_repo(db: Session, tenant_id: str) -> SqlAlchemyAdmissionNoteRepository:
    return SqlAlchemyAdmissionNoteRepository(db, tenant_id=tenant_id)


def _current_user_id(current_user: ICurrentUser) -> str | None:
    return current_user.user_id.value if current_user.user_id is not None else None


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
    return result.unwrap()


def _run_query(handler, query):
    result = handler.handle(query)
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe_request_owned(db: Session, request_id: str, tenant_id: str) -> None:
    """ID-008A ownership probe: cross-tenant access to a request is 403,
    never 404, never data; a missing request stays 404 (parity). The probe
    reads UN-scoped (P3 — reads stay legal without a tenant scope) so it
    can tell "missing" (404) from "foreign" (403); write repos stay
    tenant-scoped (ADR-028 §9)."""
    request = SqlAlchemyAdmissionRequestRepository(db).get_by_id(
        AdmissionRequestId(request_id)
    )
    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AdmissionRequest not found",
        )
    if request.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this admission request")


# ---------------------------------------------------------------------------
# Endpoints (6; OpenAPI 61 -> 67)
# ---------------------------------------------------------------------------


@router.get(
    "/admission-requests", response_model=list[AdmissionRequestResponse]
)
def list_admission_requests(
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListAdmissionRequestsHandler(_request_repo(db, tenant_id)),
        ListAdmissionRequestsQuery(tenant_id=tenant_id),
    )
    return [_to_request_response(d) for d in dtos]


@router.post(
    "/admission-requests",
    response_model=AdmissionRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admission_request(
    data: AdmissionRequestCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _request_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    validator = _AdmissionReferenceValidator(
        ProgramRepository(db), LevelRepository(db),
        CurriculumRepository(db), StudentRepository(db),
    )
    return _to_request_response(
        _run_command(
            CreateAdmissionRequestHandler(repo, uow, publisher, validator),
            CreateAdmissionRequestCommand(
                tenant_id=tenant_id,
                first_name=data.first_name,
                last_name=data.last_name,
                email=data.email,
                phone=data.phone,
                guardian_name=data.guardian_name,
                guardian_phone=data.guardian_phone,
                program_id=data.program_id,
                level_id=data.level_id,
                student_id=data.student_id,
            ),
        )
    )


@router.get(
    "/admission-requests/{request_id}",
    response_model=AdmissionRequestResponse,
)
def get_admission_request(
    request_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_request_owned(db, request_id, tenant_id)
    dto = _run_query(
        GetAdmissionRequestByIdHandler(_request_repo(db, tenant_id)),
        GetAdmissionRequestByIdQuery(
            tenant_id=tenant_id, request_id=request_id
        ),
    )
    return _to_request_response(dto)


@router.post(
    "/admission-requests/{request_id}/cancel",
    response_model=AdmissionRequestResponse,
)
def cancel_admission_request(
    request_id: str,
    current_user: ICurrentUser = Depends(require_permission("admission.cancel")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _request_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_request_response(
        _run_command(
            CancelAdmissionRequestHandler(repo, uow, publisher),
            CancelAdmissionRequestCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                cancelled_by=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/admission-requests/{request_id}/enroll",
    response_model=AdmissionRequestResponse,
)
def confirm_enrollment(
    request_id: str,
    data: EnrollmentConfirmationCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.enroll")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-033 §8 intake — Admission never writes ``students``/
    ``enrollments``; the enrollment row is created through the Enrollment
    BC's OWN surface and this endpoint confirms it (same-tenant probe on
    ``enrollment_id``), then transitions NEW -> ENROLLED (terminal)."""
    repo = _request_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_request_response(
        _run_command(
            RequestEnrollmentHandler(repo, uow, publisher, EnrollmentRepository(db)),
            RequestEnrollmentCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                enrollment_id=data.enrollment_id,
                student_id=data.student_id,
                enrolled_by=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/admission-requests/{request_id}/notes",
    response_model=AdmissionNoteResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_admission_note(
    request_id: str,
    data: AdmissionNoteCreate,
    current_user: ICurrentUser = Depends(require_permission("admission.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _request_repo(db, tenant_id)
    notes = _note_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    return _to_note_response(
        _run_command(
            AddAdmissionNoteHandler(repo, notes, uow),
            AddAdmissionNoteCommand(
                tenant_id=tenant_id,
                request_id=request_id,
                content=data.content,
                created_by=_current_user_id(current_user),
            ),
        )
    )