"""Levels API — Level bounded context (BCMP-004, ADR-031) — ADR-044
Phase 1 (Q2): Curriculum is the authoritative parent of Level
(supersedes ADR-031 §4.3 program-owned level; governance: ADR-044 §11 Q2).

Replaces the legacy service-backed router (legacy ``LevelService`` retained
additively; URL/schema/permission/error surface pattern preserved per
ADR-031 §5/§10 + delete guard R-3).

Ratified patterns (ADR-031 §4.3/§5, BCMP-003 precedent):
  * permission-gated (``levels.view/create/update/delete``)
  * tenant-scoped repositories (ADR-028 §9) — cross-tenant → 403
  * parent-curriculum existence validated same-tenant (legacy ``LevelService``
    parity, read-only) — VALIDATION → 400
  * code unique per curriculum (uq_level_code_per_curriculum) — CONFLICT → 409
  * optimistic concurrency — 409 on clash
  * delete guard — referenced levels (enrollments/groups) → 409 (R-3)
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
    CreateLevelCommand,
    DeleteLevelCommand,
    UpdateLevelCommand,
)
from app.application.program.dtos import LevelDTO
from app.application.program.handlers import (
    CreateLevelHandler,
    DeleteLevelHandler,
    GetLevelByIdHandler,
    ListLevelsHandler,
    UpdateLevelHandler,
    _LevelReferenceValidator,
)
from app.application.program.queries import GetLevelByIdQuery, ListLevelsQuery
from app.db.session import get_db
from app.domains.program.identifiers import LevelId
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.program.level_repository import (
    SqlAlchemyLevelRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.curriculum_repository import CurriculumRepository
from app.schemas.level import LevelCreate, LevelResponse, LevelUpdate

router = APIRouter(prefix="/levels", tags=["Levels"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------

def _to_response(dto: LevelDTO) -> LevelResponse:
    return LevelResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        curriculum_id=dto.curriculum_id,
        code=dto.code,
        name=dto.name,
        description=dto.description,
        display_order=dto.display_order,
        is_active=dto.is_active,
        created_at=dto.created_at or datetime.now(),
        updated_at=dto.updated_at or datetime.now(),
    )


def _repo(db: Session, tenant_id: str) -> SqlAlchemyLevelRepository:
    return SqlAlchemyLevelRepository(db, tenant_id=tenant_id)


def _validator(db: Session) -> _LevelReferenceValidator:
    """Same-tenant curriculum-exists check (legacy parity — read-only;
    ADR-044 Phase 1 Q2 single-writer retained)."""
    return _LevelReferenceValidator(CurriculumRepository(db))


def _probe_owned(db: Session, level_id: str, tenant_id: str) -> None:
    """ID-008A F4 pattern: cross-tenant access is 403, not 404."""
    if _repo(db, tenant_id).exists_by_id(LevelId(level_id)):
        return
    probe = SqlAlchemyLevelRepository(db)
    if probe.exists_by_id(LevelId(level_id)):
        raise ForbiddenHTTP("You do not have access to this level")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Level not found",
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


def _run_command(handler, command) -> LevelResponse:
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
# Endpoints — legacy surface preserved verbatim (5)
# ---------------------------------------------------------------------------

@router.get("", response_model=list[LevelResponse])
def list_levels(
    curriculum_id: str | None = None,
    current_user=Depends(require_permission("levels.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListLevelsHandler(_repo(db, tenant_id)),
        ListLevelsQuery(curriculum_id=curriculum_id),
    )
    return [_to_response(d) for d in dtos]


@router.get("/{level_id}", response_model=LevelResponse)
def get_level(
    level_id: str,
    current_user=Depends(require_permission("levels.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, level_id, tenant_id)
    dto = _run_query(
        GetLevelByIdHandler(_repo(db, tenant_id)),
        GetLevelByIdQuery(LevelId(level_id)),
    )
    return _to_response(dto)


@router.post("", response_model=LevelResponse, status_code=status.HTTP_201_CREATED)
def create_level(
    data: LevelCreate,
    current_user=Depends(require_permission("levels.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        CreateLevelHandler(repo, uow, publisher, _validator(db)),
        CreateLevelCommand(
            tenant_id=tenant_id,
            curriculum_id=data.curriculum_id,
            code=data.code,
            name=data.name,
            description=data.description,
            display_order=data.display_order,
            is_active=data.is_active,
        ),
    )


@router.put("/{level_id}", response_model=LevelResponse)
def update_level(
    level_id: str,
    data: LevelUpdate,
    current_user=Depends(require_permission("levels.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, level_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    changes = data.model_dump(exclude_unset=True)
    return _run_command(
        UpdateLevelHandler(repo, uow, publisher, _validator(db)),
        UpdateLevelCommand(LevelId(level_id), changes),
    )


@router.delete("/{level_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_level(
    level_id: str,
    current_user=Depends(require_permission("levels.delete")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, level_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    _run_command(
        DeleteLevelHandler(repo, uow, publisher),
        DeleteLevelCommand(LevelId(level_id)),
    )