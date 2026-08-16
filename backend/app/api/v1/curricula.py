"""Curricula API — ADR-044 Phase 1 (Q1): Program → 0..N Curriculum.

Follows the ratified Program/Level router patterns:
  * every endpoint is permission-gated
    (``curriculum.view/create/update/delete``)
  * every repository is tenant-scoped (ADR-028 §9) — cross-tenant access
    yields 403 (ownership probe), never data
  * optimistic concurrency via version (ConcurrencyToken) -> 409 on clash
  * error mapping: NOT_FOUND->404, CONFLICT->409 (duplicate code AND
    referenced-delete: a curriculum with levels cannot be deleted),
    VALIDATION->400 (parent program same-tenant check)
  * lifecycle: boolean ``is_active`` only (no status enum, no transitions)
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
    CreateCurriculumCommand,
    DeleteCurriculumCommand,
    UpdateCurriculumCommand,
)
from app.application.program.dtos import CurriculumDTO
from app.application.program.handlers import (
    _CurriculumReferenceValidator,
    CreateCurriculumHandler,
    DeleteCurriculumHandler,
    GetCurriculumByIdHandler,
    ListCurriculaHandler,
    UpdateCurriculumHandler,
)
from app.application.program.queries import (
    GetCurriculumByIdQuery,
    ListCurriculaQuery,
)
from app.db.session import get_db
from app.domains.program.identifiers import CurriculumId
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.program.curriculum_repository import (
    SqlAlchemyCurriculumRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.program_repository import ProgramRepository
from app.schemas.curriculum import (
    CurriculumCreate,
    CurriculumResponse,
    CurriculumUpdate,
)

router = APIRouter(prefix="/curricula", tags=["Curricula"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------

def _to_response(dto: CurriculumDTO) -> CurriculumResponse:
    return CurriculumResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        program_id=dto.program_id,
        code=dto.code,
        name=dto.name,
        description=dto.description,
        display_order=dto.display_order,
        is_active=dto.is_active,
        created_at=dto.created_at or datetime.now(),
        updated_at=dto.updated_at or datetime.now(),
    )


def _repo(db: Session, tenant_id: str) -> SqlAlchemyCurriculumRepository:
    return SqlAlchemyCurriculumRepository(db, tenant_id=tenant_id)


def _validator(db: Session) -> _CurriculumReferenceValidator:
    """Same-tenant program-exists check (legacy ProgramRepository parity)."""
    return _CurriculumReferenceValidator(ProgramRepository(db))


def _probe_owned(db: Session, curriculum_id: str, tenant_id: str) -> None:
    """Cross-tenant access is 403, not 404 (ID-008A F4 pattern)."""
    if _repo(db, tenant_id).exists_by_id(CurriculumId(curriculum_id)):
        return
    probe = SqlAlchemyCurriculumRepository(db)
    if probe.exists_by_id(CurriculumId(curriculum_id)):
        raise ForbiddenHTTP("You do not have access to this curriculum")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Curriculum not found",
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


def _run_command(handler, command) -> CurriculumResponse:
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
# Endpoints (5 — Program/Level surface parity)
# ---------------------------------------------------------------------------

@router.get("", response_model=list[CurriculumResponse])
def list_curricula(
    program_id: str | None = None,
    current_user=Depends(require_permission("curriculum.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(
        ListCurriculaHandler(_repo(db, tenant_id)),
        ListCurriculaQuery(program_id=program_id),
    )
    return [_to_response(d) for d in dtos]


@router.get("/{curriculum_id}", response_model=CurriculumResponse)
def get_curriculum(
    curriculum_id: str,
    current_user=Depends(require_permission("curriculum.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, curriculum_id, tenant_id)
    dto = _run_query(
        GetCurriculumByIdHandler(_repo(db, tenant_id)),
        GetCurriculumByIdQuery(CurriculumId(curriculum_id)),
    )
    return _to_response(dto)


@router.post("", response_model=CurriculumResponse, status_code=status.HTTP_201_CREATED)
def create_curriculum(
    data: CurriculumCreate,
    current_user=Depends(require_permission("curriculum.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        CreateCurriculumHandler(repo, uow, publisher, _validator(db)),
        CreateCurriculumCommand(
            tenant_id=tenant_id,
            program_id=data.program_id,
            code=data.code,
            name=data.name,
            description=data.description,
            display_order=data.display_order,
            is_active=data.is_active,
        ),
    )


@router.put("/{curriculum_id}", response_model=CurriculumResponse)
def update_curriculum(
    curriculum_id: str,
    data: CurriculumUpdate,
    current_user=Depends(require_permission("curriculum.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, curriculum_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    changes = data.model_dump(exclude_unset=True)
    return _run_command(
        UpdateCurriculumHandler(repo, uow, publisher, _validator(db)),
        UpdateCurriculumCommand(CurriculumId(curriculum_id), changes),
    )


@router.delete("/{curriculum_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_curriculum(
    curriculum_id: str,
    current_user=Depends(require_permission("curriculum.delete")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, curriculum_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    _run_command(
        DeleteCurriculumHandler(repo, uow, publisher),
        DeleteCurriculumCommand(CurriculumId(curriculum_id)),
    )
