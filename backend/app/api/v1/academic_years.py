"""Academic Years API — Academic Years bounded context (BCMP-011,
ADR-038).

Replacement of the legacy router (5 endpoints incl. physical DELETE —
ADR-038 R-1: delete REJECTED). Adds 4 ratified endpoints (NO DELETE —
close replaces delete through PUT ``status`` change to a soft-terminal
state):

  GET /academic-years                     (academic_years.view)
  POST /academic-years                    (academic_years.create)
  GET /academic-years/{academic_year_id}  (academic_years.view + ownership probe)
  PUT /academic-years/{academic_year_id}  (academic_years.update + ownership probe)

Patterns (BCMP-005…010 precedent):
  * every endpoint permission-gated (``academic_years.view/create/update`` —
    ADR-038 R-6; ``academic_years.delete`` REMOVED — close is the
    soft-terminal replacement)
  * tenant-scoped repositories (ADR-027) + ownership probes:
    cross-tenant access is 403 (never 404, never data)
  * error mapping: NOT_FOUND->404 (missing/cross-tenant year),
    VALIDATION->400, CONFLICT->409 (name uniqueness + date overlap +
    deactivate-guard R-3)
  * lifecycle (ADR-038 §5 only): ACTIVE <-> INACTIVE; close-guard 409,
    reactivate unrestrained, inactive->inactive 400 (no status machine)
  * ``school_id`` mirrors ``tenant_id`` in responses (zero translation,
    ADR-027); the ConcurrencyToken ``version`` is never exposed
    (ADR-028 P4); ``status`` carries the PG name-token verbatim (R-8;
    DTO casing is display mapping only)
  * dual-flag single rule (ADR-038 R-7): PUT ``is_current=true`` switches
    the current year (target -> ACTIVE; previous current auto-closed to
    CLOSED in the same transaction); ``is_current=false`` clears the flag
    only (legacy parity, no auto-close)
  * DELETE stays un-routed -> 405 Method Not Allowed (no
    ``academic_years.delete`` permission exists).

OpenAPI: the 5 legacy academic-years method surface (incl. DELETE) is
replaced by the 4 ratified methods — live counts reconciled empirically
at implementation (paths unchanged at 85; methods 116 -> 115).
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
from app.application.academic_year.commands import (
    CreateAcademicYearCommand,
    UpdateAcademicYearCommand,
)
from app.application.academic_year.dtos import AcademicYearDTO
from app.application.academic_year.handlers import (
    CreateAcademicYearHandler,
    GetAcademicYearByIdHandler,
    ListAcademicYearsHandler,
    UpdateAcademicYearHandler,
)
from app.application.academic_year.queries import (
    GetAcademicYearByIdQuery,
    ListAcademicYearsQuery,
)
from app.db.session import get_db
from app.domains.academic_year.identifiers import AcademicYearId
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.academic_year.academic_year_repository import (
    SqlAlchemyAcademicYearRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.schemas.academic_year import (
    AcademicYearCreate,
    AcademicYearResponse,
    AcademicYearStatus as AcademicYearStatusSchema,
    AcademicYearUpdate,
)

router = APIRouter(prefix="/academic-years", tags=["Academic Years"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------


def _to_academic_year_response(dto: AcademicYearDTO) -> AcademicYearResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027
    zero translation); no version exposed (ADR-028 P4); status token
    PG-verbatim (R-8)."""
    return AcademicYearResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        name=dto.name,
        start_date=dto.start_date,
        end_date=dto.end_date,
        status=AcademicYearStatusSchema(dto.status),
        is_current=dto.is_current,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _academic_year_repo(db: Session, tenant_id: str):
    return SqlAlchemyAcademicYearRepository(db, tenant_id=tenant_id)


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


def _probe_academic_year_owned(
    db: Session, academic_year_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe: cross-tenant access to an academic year
    is 403, never 404, never data; a missing year stays 404 (parity)."""
    year = SqlAlchemyAcademicYearRepository(db).get_by_id(
        AcademicYearId(academic_year_id)
    )
    if year is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Academic year not found",
        )
    if year.tenant_id != tenant_id:
        raise ForbiddenHTTP(
            "You do not have access to this academic year"
        )


# ---------------------------------------------------------------------------
# Endpoints (4; OpenAPI 85 paths — replaces the legacy 5-method surface)
# ---------------------------------------------------------------------------


@router.get("", response_model=list[AcademicYearResponse])
def list_academic_years(
    current_user: ICurrentUser = Depends(require_permission("academic_years.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListAcademicYearsHandler(_academic_year_repo(db, tenant_id)),
        ListAcademicYearsQuery(tenant_id=tenant_id),
    )
    return [_to_academic_year_response(d) for d in dtos]


@router.post(
    "",
    response_model=AcademicYearResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def create_academic_year(
    data: AcademicYearCreate,
    current_user: ICurrentUser = Depends(require_permission("academic_years.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Creates the academic year — PLANNED, or ACTIVE when created as
    current (the previous current year is auto-closed — ADR-038 R-7
    single rule). Duplicate ``name`` (per tenant) -> 409; date overlap
    -> 409; invalid dates -> 400; unknown fields -> 422 (extra-forbid)."""
    repo = _academic_year_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_academic_year_response(
        _run_command(
            CreateAcademicYearHandler(repo, uow, publisher),
            CreateAcademicYearCommand(
                tenant_id=tenant_id,
                name=data.name,
                start_date=data.start_date,
                end_date=data.end_date,
                is_current=data.is_current,
            ),
        )
    )


@router.get(
    "/{academic_year_id}", response_model=AcademicYearResponse
)
def get_academic_year(
    academic_year_id: str,
    current_user: ICurrentUser = Depends(require_permission("academic_years.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_academic_year_owned(db, academic_year_id, tenant_id)
    dto = _run_query(
        GetAcademicYearByIdHandler(_academic_year_repo(db, tenant_id)),
        GetAcademicYearByIdQuery(
            tenant_id=tenant_id, academic_year_id=academic_year_id
        ),
    )
    return _to_academic_year_response(dto)


@router.put(
    "/{academic_year_id}", response_model=AcademicYearResponse
)
def update_academic_year(
    academic_year_id: str,
    data: AcademicYearUpdate,
    current_user: ICurrentUser = Depends(require_permission("academic_years.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Field edits + the status lifecycle edge + the current-switch
    rule. **No DELETE endpoint — deactivation replaces delete** (PUT
    status change to a soft-terminal state, ADR-038 R-1): a year
    referenced by any class row cannot be closed (409, ADR-038 R-3
    close-guard)."""
    _probe_academic_year_owned(db, academic_year_id, tenant_id)
    repo = _academic_year_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_academic_year_response(
        _run_command(
            UpdateAcademicYearHandler(repo, uow, publisher),
            UpdateAcademicYearCommand(
                tenant_id=tenant_id,
                academic_year_id=academic_year_id,
                name=data.name,
                start_date=data.start_date,
                end_date=data.end_date,
                status=(
                    data.status.value
                    if data.status is not None
                    else None
                ),
                is_current=data.is_current,
            ),
        )
    )