"""Students API — Students bounded context (BCMP-010, ADR-037).

Replacement of the legacy router (5 endpoints incl. physical DELETE —
ADR-037 R-1: delete REJECTED). Adds 4 ratified endpoints (NO DELETE —
deactivation replaces delete through PUT ``status`` change to a
soft-terminal state):

  GET /students                      (students.view)
  POST /students                     (students.create)
  GET /students/{student_id}      (students.view + ownership probe)
  PUT /students/{student_id}      (students.update + ownership probe)

Patterns (BCMP-005/006/007/008/009 precedent):
  * every endpoint permission-gated (``students.view/create/update`` —
    ADR-037 §10; ``students.delete`` REMOVED — deactivation is the
    soft-terminal replacement, ADR-037 R-1)
  * tenant-scoped repositories (ADR-028 §9 / ADR-027) + ownership probes:
    cross-tenant students access is 403 (never 404, never data)
  * error mapping: NOT_FOUND->404 (missing/cross-tenant student),
    VALIDATION->400, CONFLICT->409 (student_code uniqueness R-2 + the
    deactivate-guard R-3 — a referenced student cannot be deactivated)
  * lifecycle (ADR-037 §5 only): ACTIVE <-> INACTIVE; deactivate guarded
    409, reactivate unrestrained, inactive->inactive 400 (no status
    machine)
  * ``school_id`` mirrors ``tenant_id`` in responses (zero translation,
    ADR-027); the ConcurrencyToken ``version`` is never exposed
    (ADR-028 P4); ``status``/``gender`` carry the PG name-token verbatim
    (R-8; DTO casing is display mapping only)
  * DELETE stays un-routed -> 405 Method Not Allowed (no
    ``students.delete`` permission exists).

OpenAPI: the 5 legacy students method surface (incl. DELETE) is replaced
by the 4 ratified methods — live counts reconciled empirically at
implementation (paths unchanged at 85: the two unique paths /students
+ /students/{student_id} replace the legacy equivalent; methods 117 ->
116).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi import Query
from fastapi import status as http_status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.student.commands import (
    CreateStudentCommand,
    UpdateStudentCommand,
)
from app.application.student.dtos import StudentDTO
from app.application.student.handlers import (
    CreateStudentHandler,
    GetStudentByIdHandler,
    ListStudentsHandler,
    UpdateStudentHandler,
)
from app.application.student.queries import (
    GetStudentByIdQuery,
    ListStudentsQuery,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.domains.student.entities.student import Gender
from app.domains.student.identifiers import StudentId
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.student.student_repository import (
    SqlAlchemyStudentRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.schemas.student import (
    Gender as StudentGender,
    StudentCreate,
    StudentResponse,
    StudentStatus as StudentStatusSchema,
    StudentUpdate,
)

router = APIRouter(tags=["Students"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------


def _to_student_response(dto: StudentDTO) -> StudentResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027
    zero translation); no version exposed (ADR-028 P4); status/gender
    PG tokens verbatim (R-8)."""
    return StudentResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        student_code=dto.student_code,
        first_name=dto.first_name,
        last_name=dto.last_name,
        gender=StudentGender(dto.gender),
        birth_date=dto.birth_date,
        email=dto.email,
        phone=dto.phone,
        address=dto.address,
        guardian_name=dto.guardian_name,
        guardian_phone=dto.guardian_phone,
        enrollment_date=dto.enrollment_date,
        status=StudentStatusSchema(dto.status),
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _student_repo(db: Session, tenant_id: str):
    return SqlAlchemyStudentRepository(db, tenant_id=tenant_id)


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (
        (error.message if error is not None else "Operation failed")
        or "Operation failed"
    )
    if code == "NOT_FOUND":
        return HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND, detail=detail
        )
    if code == "CONFLICT":
        return HTTPException(
            status_code=http_status.HTTP_409_CONFLICT, detail=detail
        )
    if code == "VALIDATION":
        return HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST, detail=detail
        )
    return HTTPException(
        status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=detail,
    )


def _run_command(handler, command) -> Any:
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _run_query(handler, query):
    result = handler.handle(query)
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe_student_owned(
    db: Session, student_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe: cross-tenant access to a student is 403,
    never 404, never data; a missing student stays 404 (parity)."""
    student = SqlAlchemyStudentRepository(db).get_by_id(
        StudentId(student_id)
    )
    if student is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Student not found",
        )
    if student.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this student")


# ---------------------------------------------------------------------------
# Endpoints (4; OpenAPI 85 paths — replaces the legacy 5-method surface)
# ---------------------------------------------------------------------------


@router.get("/students", response_model=list[StudentResponse])
def list_students(
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100, description="Pilot pagination: max rows (ADR-043)"),
    offset: int = Query(default=0, ge=0, description="Pilot pagination: row offset (ADR-043)"),
):
    dtos = _run_query(
        ListStudentsHandler(_student_repo(db, tenant_id)),
        ListStudentsQuery(tenant_id=tenant_id),
    )
    sliced = dtos[offset : offset + limit]
    return [_to_student_response(d) for d in sliced]


@router.post(
    "/students",
    response_model=StudentResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def create_student(
    data: StudentCreate,
    current_user: ICurrentUser = Depends(require_permission("students.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Creates the student (``status=ACTIVE`` — legacy model default;
    the create DTO carries no ``status``). Duplicate ``student_code``
    (per tenant) -> 409; unknown fields -> 422 (extra-forbid)."""
    repo = _student_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_student_response(
        _run_command(
            CreateStudentHandler(repo, uow, publisher),
            CreateStudentCommand(
                tenant_id=tenant_id,
                student_code=data.student_code,
                first_name=data.first_name,
                last_name=data.last_name,
                gender=Gender(data.gender.value),
                birth_date=data.birth_date,
                email=data.email,
                phone=data.phone,
                address=data.address,
                guardian_name=data.guardian_name,
                guardian_phone=data.guardian_phone,
                enrollment_date=data.enrollment_date,
            ),
        )
    )


@router.get("/students/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: str,
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_student_owned(db, student_id, tenant_id)
    dto = _run_query(
        GetStudentByIdHandler(_student_repo(db, tenant_id)),
        GetStudentByIdQuery(tenant_id=tenant_id, student_id=student_id),
    )
    return _to_student_response(dto)


@router.put("/students/{student_id}", response_model=StudentResponse)
def update_student(
    student_id: str,
    data: StudentUpdate,
    current_user: ICurrentUser = Depends(require_permission("students.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Field edits + the status lifecycle edge. **No DELETE endpoint —
    deactivation replaces delete** (PUT status change to a soft-terminal
    state, ADR-037 R-1): a student referenced by live enrollments/
    admission requests/assessment roster rows cannot be deactivated
    (409, deactivate-guard ADR-037 R-3)."""
    _probe_student_owned(db, student_id, tenant_id)
    repo = _student_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_student_response(
        _run_command(
            UpdateStudentHandler(repo, uow, publisher),
            UpdateStudentCommand(
                tenant_id=tenant_id,
                student_id=student_id,
                student_code=data.student_code,
                first_name=data.first_name,
                last_name=data.last_name,
                gender=(
                    Gender(data.gender.value) if data.gender is not None else None
                ),
                birth_date=data.birth_date,
                email=data.email,
                phone=data.phone,
                address=data.address,
                guardian_name=data.guardian_name,
                guardian_phone=data.guardian_phone,
                status=data.status,
            ),
        )
    )