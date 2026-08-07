"""Classes API — Classes bounded context (BCMP-012, ADR-039).

Mounted replacement of the legacy router (5 endpoints incl. physical
DELETE — ADR-039 R-1: DELETE REJECTED; last program-wide R-1
divergence, closed here). Adds 4 ratified endpoints (NO DELETE —
deactivation replaces delete through PUT ``is_active=false``):

  GET /classes                      (classes.view)
  POST /classes                     (classes.create)
  GET /classes/{class_id}           (classes.view + ownership probe)
  PUT /classes/{class_id}           (classes.update + ownership probe)

Patterns (BCMP-005…011 precedent):
  * every endpoint permission-gated (``classes.view/create/update`` —
    ADR-039 §10/R-6; ``classes.delete`` REMOVED from the seed —
    deactivation is the soft-terminal replacement, ADR-039 R-1)
  * tenant-scoped repositories (ADR-027) + ownership probes:
    cross-tenant class access is 403 (ID-008A), never 404, never data;
    missing -> 404 (parity)
  * error mapping: NOT_FOUND->404 (missing/cross-tenant class +
    program/academic-year parity probes R-02/R-03), VALIDATION->400
    (``inactive -> inactive`` — R-07), CONFLICT->409 (code uniqueness)
  * lifecycle (ADR-039 §5 only): ``is_active`` boolean toggle;
    deactivate structural guard (empty registry today, E-2/E-10),
    reactivate unrestrained
  * ``school_id`` mirrors ``tenant_id`` in responses (zero translation,
    ADR-027); the ConcurrencyToken ``version`` is never exposed
    (ADR-028 P4)
  * DELETE stays un-routed -> 405 Method Not Allowed (no
    ``classes.delete`` permission exists).

OpenAPI: the legacy 5-method classes surface (incl. DELETE) is replaced
by the 4 ratified methods — paths unchanged at 85; methods 115 -> 114.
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
from app.application.classes.commands import (
    CreateClassCommand,
    UpdateClassCommand,
)
from app.application.classes.dtos import ClassDTO
from app.application.classes.handlers import (
    CreateClassHandler,
    GetClassByIdHandler,
    ListClassesHandler,
    UpdateClassHandler,
)
from app.application.classes.queries import (
    GetClassByIdQuery,
    ListClassesQuery,
)
from app.db.session import get_db
from app.domains.classes.identifiers import ClassId
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.classes.class_repository import (
    SqlAlchemyClassRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.schemas.class_schema import (
    ClassCreate,
    ClassResponse,
    ClassUpdate,
)

router = APIRouter(prefix="/classes", tags=["Classes"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------


def _to_class_response(dto: ClassDTO) -> ClassResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027
    zero translation); no version exposed (ADR-028 P4); response shape
    legacy-parity (ADR-039 §9)."""
    return ClassResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        program_id=dto.program_id,
        academic_year_id=dto.academic_year_id,
        code=dto.code,
        name=dto.name,
        description=dto.description,
        capacity=dto.capacity,
        display_order=dto.display_order,
        is_active=dto.is_active,
    )


def _class_repo(db: Session, tenant_id: str):
    return SqlAlchemyClassRepository(db, tenant_id=tenant_id)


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


def _probe_class_owned(
    db: Session, class_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe: cross-tenant access to a class is 403,
    never 404, never data; a missing class stays 404 (parity)."""
    entity = SqlAlchemyClassRepository(db).get_by_id(ClassId(class_id))
    if entity is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Class not found",
        )
    if entity.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this class")


# ---------------------------------------------------------------------------
# Endpoints (4; OpenAPI 85 paths / 114 methods — replaces the legacy
# 5-method surface)
# ---------------------------------------------------------------------------


@router.get("", response_model=list[ClassResponse])
def list_classes(
    current_user: ICurrentUser = Depends(require_permission("classes.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListClassesHandler(_class_repo(db, tenant_id)),
        ListClassesQuery(tenant_id=tenant_id),
    )
    return [_to_class_response(d) for d in dtos]


@router.post(
    "",
    response_model=ClassResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def create_class(
    data: ClassCreate,
    current_user: ICurrentUser = Depends(require_permission("classes.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Creates the class (lands ``is_active=true`` — legacy schema
    default). Duplicate ``code`` per school -> 409 (R-01 dual-enforced);
    missing/other-tenant ``program_id`` or ``academic_year_id`` -> 404
    (R-02/R-03 parity probes, no disclosure); invalid capacity/
    display_order -> 400 (schema boundary, R-04/R-05); unknown fields ->
    422 (extra-forbid)."""
    repo = _class_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_class_response(
        _run_command(
            CreateClassHandler(repo, uow, publisher),
            CreateClassCommand(
                tenant_id=tenant_id,
                program_id=data.program_id,
                academic_year_id=data.academic_year_id,
                code=data.code,
                name=data.name,
                description=data.description,
                capacity=data.capacity,
                display_order=data.display_order,
            ),
        )
    )


@router.get(
    "/{class_id}", response_model=ClassResponse
)
def get_class(
    class_id: str,
    current_user: ICurrentUser = Depends(require_permission("classes.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_class_owned(db, class_id, tenant_id)
    dto = _run_query(
        GetClassByIdHandler(_class_repo(db, tenant_id)),
        GetClassByIdQuery(tenant_id=tenant_id, class_id=class_id),
    )
    return _to_class_response(dto)


@router.put(
    "/{class_id}", response_model=ClassResponse
)
def update_class(
    class_id: str,
    data: ClassUpdate,
    current_user: ICurrentUser = Depends(require_permission("classes.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Field edits + the ``is_active`` lifecycle edge. **No DELETE
    endpoint — deactivation replaces delete via PUT
    ``is_active=false``** (ADR-039 R-1); ``inactive -> inactive`` -> 400
    (no status machine, R-07); re-pointing program/year -> 404 on
    missing anchors (R-08); duplicate code -> 409 (R-01)."""
    _probe_class_owned(db, class_id, tenant_id)
    repo = _class_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_class_response(
        _run_command(
            UpdateClassHandler(repo, uow, publisher),
            UpdateClassCommand(
                tenant_id=tenant_id,
                class_id=class_id,
                program_id=data.program_id,
                academic_year_id=data.academic_year_id,
                code=data.code,
                name=data.name,
                description=data.description,
                capacity=data.capacity,
                display_order=data.display_order,
                is_active=data.is_active,
            ),
        )
    )