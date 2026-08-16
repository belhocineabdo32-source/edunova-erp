"""Scopes API — ADR-044 Phase 1 (Q3): Level → 0..N Scope/Unit.

Follows the ratified Program/Level router patterns:
  * every endpoint is permission-gated (``scopes.view/create/update/delete``)
  * every repository is tenant-scoped (ADR-028 §9) — cross-tenant access
    yields 403 (ownership probe), never data
  * optimistic concurrency via version (ConcurrencyToken) -> 409 on clash
  * error mapping: NOT_FOUND->404, CONFLICT->409 (duplicate code),
    VALIDATION->400 (parent level same-tenant check)
  * lifecycle: boolean ``is_active`` only (no status enum, no transitions)
  * scopes have no children — deletion is allowed (no reference gate)

The Scope domain is academic curriculum scope — NOT the lesson-level
``unit_number`` label.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.program.commands import (
    CreateScopeCommand,
    DeleteScopeCommand,
    UpdateScopeCommand,
)
from app.application.program.dtos import ScopeDTO
from app.application.program.handlers import (
    _ScopeReferenceValidator,
    CreateScopeHandler,
    DeleteScopeHandler,
    GetScopeByIdHandler,
    ListScopesHandler,
    UpdateScopeHandler,
)
from app.application.program.queries import (
    GetScopeByIdQuery,
    ListScopesQuery,
)
from app.db.session import get_db
from app.domains.program.identifiers import ScopeId
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.program.level_repository import (
    SqlAlchemyLevelRepository,
)
from app.infrastructure.persistence.program.scope_repository import (
    SqlAlchemyScopeRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.schemas.scope import ScopeCreate, ScopeResponse, ScopeUpdate

router = APIRouter(prefix="/scopes", tags=["Scopes"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------

def _to_response(dto: ScopeDTO) -> ScopeResponse:
    return ScopeResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        level_id=dto.level_id,
        code=dto.code,
        name=dto.name,
        description=dto.description,
        display_order=dto.display_order,
        is_active=dto.is_active,
        created_at=dto.created_at or datetime.now(),
        updated_at=dto.updated_at or datetime.now(),
    )


def _repo(db: Session, tenant_id: str) -> SqlAlchemyScopeRepository:
    return SqlAlchemyScopeRepository(db, tenant_id=tenant_id)


def _validator(db: Session, tenant_id: str) -> _ScopeReferenceValidator:
    """Same-tenant level-exists check (tenant-scoped domain repository)."""
    return _ScopeReferenceValidator(SqlAlchemyLevelRepository(db, tenant_id=tenant_id))


def _probe_owned(db: Session, scope_id: str, tenant_id: str) -> None:
    """Cross-tenant access is 403, not 404 (ID-008A F4 pattern)."""
    if _repo(db, tenant_id).exists_by_id(ScopeId(scope_id)):
        return
    probe = SqlAlchemyScopeRepository(db)
    if probe.exists_by_id(ScopeId(scope_id)):
        raise ForbiddenHTTP("You do not have access to this scope")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Scope not found",
    )


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (
        (error.message if error is not None else "Operation failed")
        or "Operation failed"
    )
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "CONFLICT":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail,
    )


def _run_command(handler, command) -> ScopeResponse:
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
# Endpoints (5 — Level surface parity)
# ---------------------------------------------------------------------------

@router.get("", response_model=list[ScopeResponse])
def list_scopes(
    level_id: str | None = None,
    current_user=Depends(require_permission("scopes.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListScopesHandler(_repo(db, tenant_id)),
        ListScopesQuery(level_id=level_id),
    )
    return [_to_response(d) for d in dtos]


@router.get("/{scope_id}", response_model=ScopeResponse)
def get_scope(
    scope_id: str,
    current_user=Depends(require_permission("scopes.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, scope_id, tenant_id)
    dto = _run_query(
        GetScopeByIdHandler(_repo(db, tenant_id)),
        GetScopeByIdQuery(ScopeId(scope_id)),
    )
    return _to_response(dto)


@router.post("", response_model=ScopeResponse, status_code=status.HTTP_201_CREATED)
def create_scope(
    data: ScopeCreate,
    current_user=Depends(require_permission("scopes.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        CreateScopeHandler(repo, uow, publisher, _validator(db, tenant_id)),
        CreateScopeCommand(
            tenant_id=tenant_id,
            level_id=data.level_id,
            code=data.code,
            name=data.name,
            description=data.description,
            display_order=data.display_order,
            is_active=data.is_active,
        ),
    )


@router.put("/{scope_id}", response_model=ScopeResponse)
def update_scope(
    scope_id: str,
    data: ScopeUpdate,
    current_user=Depends(require_permission("scopes.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, scope_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    changes = data.model_dump(exclude_unset=True)
    return _run_command(
        UpdateScopeHandler(repo, uow, publisher, _validator(db, tenant_id)),
        UpdateScopeCommand(ScopeId(scope_id), changes),
    )


@router.delete("/{scope_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scope(
    scope_id: str,
    current_user=Depends(require_permission("scopes.delete")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, scope_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    _run_command(
        DeleteScopeHandler(repo, uow, publisher),
        DeleteScopeCommand(ScopeId(scope_id)),
    )
