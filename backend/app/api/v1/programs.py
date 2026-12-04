"""Programs API — Program bounded context (BCMP-004, ADR-031).

Replaces the legacy service-backed router (legacy ``ProgramService`` retained
additively for the legacy model; URL/schema/permission/error surface preserved
verbatim per ADR-031 §5/§10 + delete guard R-3).

Follows the ratified patterns:
  * every endpoint is permission-gated (``programs.view/create/update/delete``)
  * every repository is tenant-scoped (ADR-028 §9) — cross-tenant access
    yields 403 (ownership probe), never data
  * optimistic concurrency via version (ConcurrencyToken) -> 409 on clash
  * error mapping: NOT_FOUND->404, CONFLICT->409 (duplicate code AND
    referenced-delete R-3), VALIDATION->400
  * lifecycle: boolean ``is_active`` only (ADR-031 §5 — NO status enum, no
    transitions); ``is_active`` is a plain PUT field

ACT-23 (ADR-033 §20 Amendment A2) adds one field to the create/update/response
bodies — ``requires_placement_test`` — and **no endpoint, no command and no
permission code**. The URL surface is still the same five routes, the codes are
still ``programs.view/create/update/delete`` (§20.9), and the flag is a plain
PUT field on the same footing as ``is_active``. Nothing here reads the flag or
acts on it: the gate on admission approval is Admission's own guard (§20.7,
ACT-25), and no ``PlacementPolicy`` exists to consult (§20.8).

R-2.2 adds one more field on the same terms — ``subject_id``, the authoritative
Subject → Program reference (Product Truth V3 §8.1). Still five routes, still
the same four permission codes, still no new command: it is a plain create/PUT
field. A supplied id must resolve to a Subject in the caller's own tenant or the
request is rejected 400 (VALIDATION); ``null`` is accepted and means "not
recorded". ``list_programs`` deliberately keeps returning inactive programs —
R-2.3 filters at the point of offering, in the creation selectors, so that
historical and administrative views stay complete.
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
    CreateProgramCommand,
    DeleteProgramCommand,
    UpdateProgramCommand,
)
from app.application.program.dtos import ProgramDTO
from app.application.program.handlers import (
    CreateProgramHandler,
    DeleteProgramHandler,
    GetProgramByIdHandler,
    ListProgramsHandler,
    UpdateProgramHandler,
    _ProgramReferenceValidator,
)
from app.application.program.queries import (
    GetProgramByIdQuery,
    ListProgramsQuery,
)
from app.db.session import get_db
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import ProgramId
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.program.program_repository import (
    SqlAlchemyProgramRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.subject_repository import (
    SubjectRepository as LegacySubjectRepository,
)
from app.schemas.program import (
    ProgramCreate,
    ProgramResponse,
    ProgramUpdate,
)

router = APIRouter(prefix="/programs", tags=["Programs"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------

def _to_response(dto: ProgramDTO) -> ProgramResponse:
    return ProgramResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        code=dto.code,
        name=dto.name,
        description=dto.description,
        display_order=dto.display_order,
        is_active=dto.is_active,
        # ACT-23 (ADR-033 §20.6/§20.8) — the one released Program column.
        # ``version`` is still absent from the response: the flag is exposed,
        # the ConcurrencyToken is not (ADR-028 P4).
        requires_placement_test=dto.requires_placement_test,
        # R-2.2 — the authoritative Subject → Program reference. Exposed as the
        # id only: the frontend joins it against the Subject list it already
        # loads, instead of keying a hardcoded map off ``name``.
        subject_id=dto.subject_id,
        created_at=dto.created_at or datetime.now(),
        updated_at=dto.updated_at or datetime.now(),
    )


def _repo(db: Session, tenant_id: str) -> SqlAlchemyProgramRepository:
    return SqlAlchemyProgramRepository(db, tenant_id=tenant_id)


def _validator(
    db: Session, repo: SqlAlchemyProgramRepository,
) -> _ProgramReferenceValidator:
    """R-2.2: the validator now also needs a Subject reader. The legacy
    ``SubjectRepository`` is constructed read-only from the same session — no
    second writer, no Subject mutation from this router."""
    return _ProgramReferenceValidator(repo, LegacySubjectRepository(db))


def _probe_owned(db: Session, program_id: str, tenant_id: str) -> None:
    """ID-008A F4 pattern: cross-tenant access is 403, not 404."""
    if _repo(db, tenant_id).exists_by_id(ProgramId(program_id)):
        return
    probe = SqlAlchemyProgramRepository(db)
    if probe.exists_by_id(ProgramId(program_id)):
        raise ForbiddenHTTP("You do not have access to this program")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Program not found",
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


def _run_command(handler, command) -> ProgramResponse:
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

@router.get("", response_model=list[ProgramResponse])
def list_programs(
    current_user=Depends(require_permission("programs.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    dtos = _run_query(ListProgramsHandler(_repo(db, tenant_id)), ListProgramsQuery())
    return [_to_response(d) for d in dtos]


@router.get("/{program_id}", response_model=ProgramResponse)
def get_program(
    program_id: str,
    current_user=Depends(require_permission("programs.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, program_id, tenant_id)
    dto = _run_query(
        GetProgramByIdHandler(_repo(db, tenant_id)),
        GetProgramByIdQuery(ProgramId(program_id)),
    )
    return _to_response(dto)


@router.post("", response_model=ProgramResponse, status_code=status.HTTP_201_CREATED)
def create_program(
    data: ProgramCreate,
    current_user=Depends(require_permission("programs.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        CreateProgramHandler(repo, uow, publisher, _validator(db, repo)),
        CreateProgramCommand(
            tenant_id=tenant_id,
            code=data.code,
            name=data.name,
            description=data.description,
            display_order=data.display_order,
            is_active=data.is_active,
            requires_placement_test=data.requires_placement_test,
            subject_id=data.subject_id,
        ),
    )


@router.put("/{program_id}", response_model=ProgramResponse)
def update_program(
    program_id: str,
    data: ProgramUpdate,
    current_user=Depends(require_permission("programs.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, program_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    changes = data.model_dump(exclude_unset=True)
    return _run_command(
        UpdateProgramHandler(repo, uow, publisher, _validator(db, repo)),
        UpdateProgramCommand(ProgramId(program_id), changes),
    )


@router.delete("/{program_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_program(
    program_id: str,
    current_user=Depends(require_permission("programs.delete")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, program_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    _run_command(
        DeleteProgramHandler(repo, uow, publisher),
        DeleteProgramCommand(ProgramId(program_id)),
    )