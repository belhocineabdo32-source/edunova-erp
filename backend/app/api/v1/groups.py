"""Groups API — Group bounded context (BCMP-003, ADR-030).

Replaces the legacy service-backed router (legacy ``GroupService`` retained
additively for the legacy model; API surface preserved verbatim per ADR-030
§5/§11 + one additive endpoint ``POST /groups/{id}/status``).

Follows the ratified patterns:
  * every endpoint is permission-gated (``groups.view/create/update/delete``)
  * every repository is tenant-scoped (ADR-028 §9) — cross-tenant access
    yields 403 (ownership probe), never data
  * optimistic concurrency via version (ConcurrencyToken) -> 409 on clash
  * error mapping: NOT_FOUND->404, CONFLICT->409, INVALID_STATE->422
    (rejected lifecycle transitions, capacity configuration), VALIDATION->400
  * lifecycle: 6-state matrix per ADR-030 §5 (PLANNING/OPEN/ACTIVE/PAUSED/
    COMPLETED/ARCHIVED — PG enum name-tokens, zero translation)
  * delete guard (ADR-030 R-3): referenced groups -> 409 (identity frozen)
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.group.commands import (
    CreateGroupCommand,
    DeleteGroupCommand,
    TransitionGroupCommand,
    UpdateGroupCommand,
)
from app.application.group.dtos import GroupDTO, GroupOccupancyDTO
from app.application.group.handlers import (
    CreateGroupHandler,
    DeleteGroupHandler,
    GetGroupByIdHandler,
    GetGroupOccupancyHandler,
    ListGroupsHandler,
    TransitionGroupHandler,
    UpdateGroupHandler,
    _ReferenceValidator,
)
from app.application.group.queries import (
    GetGroupByIdQuery,
    GetGroupOccupancyQuery,
    ListGroupsQuery,
)
from app.db.session import get_db
from app.domains.group.value_objects.group_status import GroupStatus
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import GroupId
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.enrollment.enrollment_repository import (
    SqlAlchemyEnrollmentRepository,
)
from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)
from app.infrastructure.persistence.identifier.identifier_sequence_repository import (
    IdentifierSequenceRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.application.identifier.sequence_service import IdentifierSequenceService
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.subject_repository import SubjectRepository

router = APIRouter(prefix="/groups", tags=["Groups"])


# ---------------------------------------------------------------------------
# Schemas — legacy surface preserved verbatim (ADR-030 §5)
# ---------------------------------------------------------------------------

class GroupBase(BaseModel):
    name: str = Field(max_length=100)
    branch: str | None = Field(default=None, max_length=100)
    min_capacity: int = Field(default=1, ge=1)
    max_capacity: int = Field(default=30, ge=1)
    status: GroupStatus = GroupStatus.PLANNING
    is_active: bool = True

    model_config = ConfigDict(use_enum_values=False)


class GroupCreate(GroupBase):
    """RATIFIED identifier system: when ``segment`` (K/T/S/GA) is provided
    the operational code ``EN-K-L2-G02`` is generated server-side and any
    client ``code`` is preserved as ``legacy_source_code``; otherwise a
    manual ``code`` is used (legacy/manual path).

    D2 optional academic depth: ``subject_id`` is always required;
    ``program_id`` and ``level_id`` are optional and may be omitted/NULL when
    the real academic structure does not use them.
    """

    code: str | None = Field(default=None, max_length=20)
    segment: str | None = None
    subject_id: str
    program_id: str | None = None
    level_id: str | None = None
    # S4 (F-DP-03) — optional logical book package assignment.
    book_package_id: str | None = None


class GroupUpdate(BaseModel):
    code: str | None = Field(default=None, max_length=20)
    name: str | None = Field(default=None, max_length=100)
    branch: str | None = Field(default=None, max_length=100)
    min_capacity: int | None = Field(default=None, ge=1)
    max_capacity: int | None = Field(default=None, ge=1)
    status: GroupStatus | None = None
    is_active: bool | None = None
    subject_id: str | None = None
    program_id: str | None = None
    level_id: str | None = None
    # S4 (F-DP-03) — assigning/replacing/clearing the group's book package.
    book_package_id: str | None = None
    # Immutable for operational groups (rejected by the handler).
    segment: str | None = None


class GroupResponse(GroupBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str
    code: str
    segment: str | None = None
    legacy_source_code: str | None = None
    subject_id: str
    program_id: str | None = None
    level_id: str | None = None
    book_package_id: str | None = None
    created_at: datetime
    updated_at: datetime
    version: int = 1


class TransitionGroupRequest(BaseModel):
    """Additive endpoint (ADR-030 §5): matrix-gated status transition."""

    status: GroupStatus


class GroupOccupancyResponse(BaseModel):
    """CAP-04 — the occupied-seat fact for one group (OD-G7).

    A separate, additive read model: ``GroupResponse`` is untouched, so no
    existing group read gains a count. The two fields are the whole contract —
    no available seats, no capacity, no full/available state, no percentage,
    no threshold — because OD-G7 authorized the fact and nothing derived from
    comparing it to ``max_capacity``.
    """

    group_id: str
    occupied_count: int


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------

def _to_response(dto: GroupDTO) -> GroupResponse:
    return GroupResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        code=dto.code,
        segment=dto.segment,
        legacy_source_code=dto.legacy_source_code,
        name=dto.name,
        branch=dto.branch,
        min_capacity=dto.min_capacity,
        max_capacity=dto.max_capacity,
        status=GroupStatus(dto.status),
        is_active=dto.is_active,
        subject_id=dto.subject_id,
        program_id=dto.program_id,
        level_id=dto.level_id,
        book_package_id=dto.book_package_id,
        created_at=dto.created_at or datetime.now(),
        updated_at=dto.updated_at or datetime.now(),
        version=dto.version,
    )


def _repo(db: Session, tenant_id: str) -> SqlAlchemyGroupRepository:
    return SqlAlchemyGroupRepository(db, tenant_id=tenant_id)


def _occupancy_repo(db: Session, tenant_id: str) -> SqlAlchemyEnrollmentRepository:
    """CAP-04 — the ``GroupOccupancyRepository`` adapter, tenant-scoped.

    ``enrollments`` belongs to the Enrollment bounded context, so the count
    comes from its repository (the same adapter that already implements the
    aggregate and paged-read ports) rather than from a new persistence model.
    Scoping it with the authenticated tenant here is what makes another
    tenant's group count 0 (ADR-027 / ID-008A F4).
    """
    return SqlAlchemyEnrollmentRepository(db, tenant_id=tenant_id)


def _validator(db: Session) -> _ReferenceValidator:
    return _ReferenceValidator(
        db,
        SubjectRepository(db),
        ProgramRepository(db),
        LevelRepository(db),
        CurriculumRepository(db),
    )


def _probe_owned(db: Session, group_id: str, tenant_id: str) -> None:
    """ID-008A F4 pattern: cross-tenant access is 403, not 404."""
    if _repo(db, tenant_id).exists_by_id(GroupId(group_id)):
        return
    probe = SqlAlchemyGroupRepository(db)
    if probe.exists_by_id(GroupId(group_id)):
        raise ForbiddenHTTP("You do not have access to this group")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Group not found",
    )


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (error.message if error is not None else "Operation failed") or "Operation failed"
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "INVALID_STATE":
        # Rejected lifecycle transitions + capacity configuration → 422
        # (legacy GroupCapacityException parity was 422).
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)
    if code == "CONFLICT":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail,
    )


def _run_command(handler, command) -> GroupResponse:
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
# Endpoints — legacy surface (5) + additive status transition (1)
# ---------------------------------------------------------------------------

@router.get("", response_model=list[GroupResponse])
def list_groups(
    current_user=Depends(require_permission("groups.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100, description="Pilot pagination: max rows (ADR-043)"),
    offset: int = Query(default=0, ge=0, description="Pilot pagination: row offset (ADR-043)"),
    # ACT-29 (Enrollment V2) — optional academic-path filters. The enrolment
    # desk asks for "the groups this enrollment could join", which is an
    # equality on the three columns the group already carries; answering it
    # server-side keeps the desk from paging the whole catalogue and filtering
    # in the browser. Omit them and this is the list that shipped.
    subject_id: str | None = Query(default=None, description="Only groups on this subject"),
    program_id: str | None = Query(default=None, description="Only groups on this program"),
    level_id: str | None = Query(default=None, description="Only groups on this level"),
):
    dtos = _run_query(
        ListGroupsHandler(_repo(db, tenant_id)),
        ListGroupsQuery(
            subject_id=subject_id, program_id=program_id, level_id=level_id
        ),
    )
    sliced = dtos[offset : offset + limit]
    return [_to_response(d) for d in sliced]


@router.get("/{group_id}", response_model=GroupResponse)
def get_group(
    group_id: str,
    current_user=Depends(require_permission("groups.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, group_id, tenant_id)
    dto = _run_query(
        GetGroupByIdHandler(_repo(db, tenant_id)),
        GetGroupByIdQuery(GroupId(group_id)),
    )
    return _to_response(dto)


@router.get("/{group_id}/occupancy", response_model=GroupOccupancyResponse)
def get_group_occupancy(
    group_id: str,
    current_user=Depends(require_permission("groups.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """CAP-04 — how many seats of this group are occupied (OD-G7).

    A seat is occupied when the enrollment is ``ACTIVE`` **and** its current
    group is this group; ``PAUSED``, ``PENDING``, ``WAITING_PLACEMENT``,
    ``WAITING_PAYMENT`` and every terminal status do not occupy one. The count
    is a SQL ``COUNT`` — no roster is loaded and no other group is scanned.

    Bounded sub-resource of the group, following the ``POST
    /groups/{id}/status`` precedent, so ``GET /groups`` and ``GET
    /groups/{id}`` keep exactly the payload they ship today. Authorization is
    the existing ``groups.view`` permission (no new permission, no role name)
    and the ownership probe runs first, so another tenant's group is 403 and an
    unknown group is 404 rather than a count of 0.
    """
    _probe_owned(db, group_id, tenant_id)
    dto: GroupOccupancyDTO = _run_query(
        GetGroupOccupancyHandler(
            _repo(db, tenant_id), _occupancy_repo(db, tenant_id)
        ),
        GetGroupOccupancyQuery(GroupId(group_id)),
    )
    return GroupOccupancyResponse(
        group_id=dto.group_id, occupied_count=dto.occupied_count
    )


@router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
def create_group(
    data: GroupCreate,
    current_user=Depends(require_permission("groups.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()

    # RATIFIED identifier system: when an Educational Segment is provided
    # the operational code EN-<SUBJECT>-<SEGMENT>-<LEVEL>-G<NN> is generated
    # server-side (atomic, concurrency-safe) and any client code is
    # preserved as legacy_source_code. Without a segment, a manual code is
    # used (legacy/manual path preserved for existing integrations).
    segment = data.segment
    legacy = None
    if segment is not None:
        if data.level_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Level is required to generate an operational group code "
                    "from an educational segment"
                ),
            )
        subject = SubjectRepository(db).get_by_id(data.subject_id)
        # RATIFIED: the Group-code subject segment is the canonical
        # Subject.token, used verbatim — never subject.code/subject.name.
        # A Subject without a canonical token blocks generation explicitly.
        if subject is None or subject.token is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Subject has no canonical token — operational group "
                    "code cannot be generated"
                ),
            )
        level = LevelRepository(db).get_by_id(data.level_id)
        if level is None or not level.code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Level is required to generate an operational group code "
                    "from an educational segment"
                ),
            )
        code = IdentifierSequenceService(
            IdentifierSequenceRepository(db)
        ).next_group_code(
            tenant_id,
            data.subject_id,
            subject.token,
            segment,
            data.level_id,
            level.code,
        )
        legacy = data.code or None
    elif data.code is not None:
        code = data.code
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group code is required when no educational segment is provided",
        )

    return _run_command(
        CreateGroupHandler(repo, uow, publisher, _validator(db)),
        CreateGroupCommand(
            tenant_id=tenant_id,
            subject_id=data.subject_id,
            program_id=data.program_id,
            level_id=data.level_id,
            book_package_id=data.book_package_id,
            code=code,
            segment=segment,
            legacy_source_code=legacy,
            name=data.name,
            branch=data.branch,
            min_capacity=data.min_capacity,
            max_capacity=data.max_capacity,
        ),
    )


@router.put("/{group_id}", response_model=GroupResponse)
def update_group(
    group_id: str,
    data: GroupUpdate,
    current_user=Depends(require_permission("groups.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, group_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    changes = data.model_dump(exclude_unset=True)
    return _run_command(
        UpdateGroupHandler(repo, uow, publisher, _validator(db)),
        UpdateGroupCommand(GroupId(group_id), changes),
    )


@router.post("/{group_id}/status", response_model=GroupResponse)
def transition_group(
    group_id: str,
    data: TransitionGroupRequest,
    current_user=Depends(require_permission("groups.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Additive endpoint (ADR-030 §5) — lifecycle matrix enforced."""
    _probe_owned(db, group_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        TransitionGroupHandler(repo, uow, publisher),
        TransitionGroupCommand(GroupId(group_id), data.status.value),
    )


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(
    group_id: str,
    current_user=Depends(require_permission("groups.delete")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, group_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    _run_command(
        DeleteGroupHandler(repo, uow, publisher),
        DeleteGroupCommand(GroupId(group_id)),
    )
