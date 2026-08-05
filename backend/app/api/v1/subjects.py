"""Subjects API — Subjects bounded context (BCMP-009, ADR-036).

Mounted replacement of the dead legacy router (authored at ID-008A but
never mounted — ``PROJECT_STATUS`` deferred item, resolved here). Adds 4
ratified endpoints (NO DELETE — ADR-036 R-1; deactivation replaces
delete through PUT ``is_active=false``):

  GET /subjects                      (subjects.view)
  POST /subjects                     (subjects.create)
  GET /subjects/{subject_id}         (subjects.view + ownership probe)
  PUT /subjects/{subject_id}         (subjects.update + ownership probe)

Patterns (BCMP-005/006/007/008 precedent):
  * every endpoint permission-gated (``subjects.view/create/update`` —
    ADR-036 §10; ``subjects.delete`` REMOVED — deactivation is the
    soft-terminal replacement, ADR-036 R-1)
  * tenant-scoped repositories (ADR-028 §9 / ADR-027) + ownership probes:
    cross-tenant subject access is 403 (ID-008A), never 404, never data
  * error mapping: NOT_FOUND->404 (missing/cross-tenant subject),
    VALIDATION->400, CONFLICT->409 (code/name uniqueness + the
    deactivate-guard — a referenced subject cannot be deactivated)
  * lifecycle (ADR-036 §5 only): ``is_active`` boolean toggle;
    deactivate guarded 409, reactivate unrestrained
  * ``school_id`` mirrors ``tenant_id`` in responses (zero translation,
    ADR-027); the ConcurrencyToken ``version`` is never exposed
    (ADR-028 P4)

OpenAPI 83 -> 85 paths / 113 -> 117 methods (reconciled empirically at
implementation — the pre-implementation ADR-036 §14 expectation of
"84 paths" counted the 2 new unique paths as 1; actual live arithmetic:
GET/POST /subjects + GET/PUT /subjects/{subject_id} = +2 paths,
+4 methods).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi import status as http_status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.subject.commands import (
    CreateSubjectCommand,
    UpdateSubjectCommand,
)
from app.application.subject.dtos import SubjectDTO
from app.application.subject.handlers import (
    CreateSubjectHandler,
    GetSubjectByIdHandler,
    ListSubjectsHandler,
    UpdateSubjectHandler,
)
from app.application.subject.queries import (
    GetSubjectByIdQuery,
    ListSubjectsQuery,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.domains.subject.identifiers import SubjectId
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.subject.subject_repository import (
    SqlAlchemySubjectRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.schemas.subject import (
    SubjectCreate,
    SubjectResponse,
    SubjectUpdate,
)

router = APIRouter(tags=["Subjects"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------


def _to_subject_response(dto: SubjectDTO) -> SubjectResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027
    zero translation); no version exposed (ADR-028 P4)."""
    return SubjectResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        code=dto.code,
        name=dto.name,
        description=dto.description,
        display_order=dto.display_order,
        color=dto.color,
        icon=dto.icon,
        is_active=dto.is_active,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _subject_repo(db: Session, tenant_id: str):
    return SqlAlchemySubjectRepository(db, tenant_id=tenant_id)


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


def _probe_subject_owned(
    db: Session, subject_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe: cross-tenant access to a subject is 403,
    never 404, never data; a missing subject stays 404 (parity)."""
    subject = SqlAlchemySubjectRepository(db).get_by_id(
        SubjectId(subject_id)
    )
    if subject is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Subject not found",
        )
    if subject.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this subject")


# ---------------------------------------------------------------------------
# Endpoints (4; OpenAPI 83 -> 85 paths / 113 -> 117 methods)
# ---------------------------------------------------------------------------


@router.get("/subjects", response_model=list[SubjectResponse])
def list_subjects(
    current_user: ICurrentUser = Depends(require_permission("subjects.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListSubjectsHandler(_subject_repo(db, tenant_id)),
        ListSubjectsQuery(tenant_id=tenant_id),
    )
    return [_to_subject_response(d) for d in dtos]


@router.post(
    "/subjects",
    response_model=SubjectResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def create_subject(
    data: SubjectCreate,
    current_user: ICurrentUser = Depends(require_permission("subjects.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Creates the subject (``is_active=true`` — legacy schema default).
    Duplicate code/name (per tenant) -> 409; unknown fields -> 422
    (extra-forbid)."""
    repo = _subject_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_subject_response(
        _run_command(
            CreateSubjectHandler(repo, uow, publisher),
            CreateSubjectCommand(
                tenant_id=tenant_id,
                code=data.code,
                name=data.name,
                description=data.description,
                display_order=data.display_order,
                color=data.color,
                icon=data.icon,
            ),
        )
    )


@router.get("/subjects/{subject_id}", response_model=SubjectResponse)
def get_subject(
    subject_id: str,
    current_user: ICurrentUser = Depends(require_permission("subjects.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_subject_owned(db, subject_id, tenant_id)
    dto = _run_query(
        GetSubjectByIdHandler(_subject_repo(db, tenant_id)),
        GetSubjectByIdQuery(tenant_id=tenant_id, subject_id=subject_id),
    )
    return _to_subject_response(dto)


@router.put("/subjects/{subject_id}", response_model=SubjectResponse)
def update_subject(
    subject_id: str,
    data: SubjectUpdate,
    current_user: ICurrentUser = Depends(require_permission("subjects.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Field edits + the ``is_active`` lifecycle edge. **No DELETE
    endpoint — deactivation replaces delete** (``is_active=false``,
    ADR-036 R-1): a subject referenced by live enrollments/groups cannot
    be deactivated (409, deactivate-guard ADR-036 R-3)."""
    _probe_subject_owned(db, subject_id, tenant_id)
    repo = _subject_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_subject_response(
        _run_command(
            UpdateSubjectHandler(repo, uow, publisher),
            UpdateSubjectCommand(
                tenant_id=tenant_id,
                subject_id=subject_id,
                code=data.code,
                name=data.name,
                description=data.description,
                display_order=data.display_order,
                color=data.color,
                icon=data.icon,
                is_active=data.is_active,
            ),
        )
    )