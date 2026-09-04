"""Teacher-assignment API — the Group-owned Teacher->Group assignment (ACT-28).

Authorized by ``governance/EDUNOVA_GOV_11_TEACHER_ASSIGNMENT_API_SLICE_
IMPLEMENTATION_AUTHORIZATION_ACT.md`` over the RATIFIED teacher-assignment
domain (``governance/EDUNOVA_TEACHER_ASSIGNMENT_RATIFICATION.md`` R1-R14,
BD-005). The domain, the handlers, the repositories and the two tables
already existed; this module is the missing route surface, and nothing more.

Acceptance target (GOV-11 §4.6): **"Who teaches Group A?" is answerable from
the group.** Product Truth §9 T-4 records that question as MISSING and §21.2
records the coordinator's staffing job as impossible today.

Surface (4 routes — assignment is owned by the Group, so the group owns the
path; the teacher-scoped read answers "which groups does this teacher take?"
for the teacher detail screen):

  GET  /groups/{group_id}/teachers                        (groups.view)
  POST /groups/{group_id}/teachers                        (groups.update)
  POST /groups/{group_id}/teachers/{assignment_id}/end    (groups.update)
  GET  /teachers/{teacher_id}/groups                      (groups.view)

Load-bearing constraints, each one a condition of GOV-11:

  * **Gate is ``groups.*``, never ``teaching.*``** (GOV-11 §2). The baseline
    ``Teacher`` role holds ``teaching.view``/``teaching.update`` and no
    ``groups.*`` code; gating a staffing write on ``teaching.update`` would
    hand every teacher the coordinator's authority and overturn R8. A
    principal holding ``teaching.update`` but not ``groups.update`` gets 403,
    and that is intended.
  * **No DELETE** (GOV-11 §4.1, R4/R5). "Unassign" closes the interval; a
    teacher change leaves two rows, never one rewritten row. No route offers
    a delete, so DELETE on these paths is 405 by construction.
  * **No capability precondition** (GOV-11 §3). ``teacher_subject_capability``
    is NOT consulted: R1 makes capability a record and not a gate, R13
    forbids inventing a Teacher/Subject/Group eligibility mapping, and the
    table holds zero rows so enforcing it would refuse every assignment.
  * **No compensation field of any kind** (GOV-11 §4.4, T-8/GD-6). The
    response carries ids, role, interval, notes and timestamps. It does not
    join the teacher record, so no salary/rate/payroll value can ride along.
  * **No ``version``** at the boundary (ADR-028 P4, TI-5) — the DTO has one,
    the schema does not.
  * **No teacher name** in the payload. P-06 name resolution belongs to the
    read surface and is gated on ``teachers.view``, which the existing
    teachers API already enforces; resolving it here would widen teacher
    reads to every ``groups.view`` holder, which GOV-11 §4.4 refuses.
  * Tenant-scoped repositories (ADR-027, R14) + ID-008A F4 ownership probes:
    **cross-tenant is 403, missing is 404.**
  * Only the R12 conflict rule (at most one active PRIMARY per group per
    effective time), already enforced by ``AssignGroupTeacherHandler``. No
    calendar, room or workload rule — the Scheduling BC is NOT_DECIDED.

Schema: **none**. Both tables were created by migration ``q1b2c3d4e5f6``;
this act adds no column, no index, no migration and no seed row.
"""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.teacher_assignment.commands import (
    AssignGroupTeacherCommand,
    EndGroupTeacherAssignmentCommand,
)
from app.application.teacher_assignment.dtos import GroupTeacherAssignmentDTO
from app.application.teacher_assignment.handlers import (
    AssignGroupTeacherHandler,
    EndGroupTeacherAssignmentHandler,
    ListGroupAssignmentsHandler,
    _ReferenceValidator,
)
from app.application.teacher_assignment.queries import ListGroupAssignmentsQuery
from app.db.session import get_db
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import GroupId
from app.domains.shared.result import Failure, Result
from app.domains.teacher_assignment.identifiers import GroupTeacherAssignmentId
from app.domains.teacher_assignment.value_objects import AssignmentRole
from app.domains.teachers.identifiers import TeacherId
from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)
from app.infrastructure.persistence.teacher_assignment.repositories import (
    SqlAlchemyGroupTeacherAssignmentRepository,
)
from app.infrastructure.persistence.teachers.teacher_repository import (
    SqlAlchemyTeacherRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork

router = APIRouter(tags=["Teacher Assignment"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class GroupTeacherAssignmentResponse(BaseModel):
    """The whole authorized payload (GOV-11 §4.4).

    Deliberately absent, and each absence is a rule rather than an omission:
      * ``version`` — concurrency token, never crosses the boundary
        (ADR-028 P4 / TI-5)
      * ``salary`` / ``rate`` / any derived cost — T-8 is a live defect and
        GD-6 is unruled; a new surface must not carry compensation
      * ``teacher_name`` — resolved by the read surface under
        ``teachers.view`` (P-06), not widened to ``groups.view`` holders
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    # ADR-027: ``school_id`` mirrors ``tenant_id`` at the boundary.
    school_id: str
    group_id: str
    teacher_id: str
    role: AssignmentRole
    effective_from: date
    effective_to: date | None = None
    notes: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class AssignGroupTeacherRequest(BaseModel):
    """R2/R3/R4 — a teacher, a role, and an interval. Nothing else."""

    model_config = ConfigDict(extra="forbid")

    teacher_id: str = Field(min_length=1)
    effective_from: date
    effective_to: date | None = None
    role: AssignmentRole = AssignmentRole.PRIMARY
    notes: str | None = Field(default=None, max_length=1000)


class EndGroupTeacherAssignmentRequest(BaseModel):
    """R4 — "unassign" closes the open interval; it never deletes a row."""

    model_config = ConfigDict(extra="forbid")

    effective_to: date


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------

def _to_response(dto: GroupTeacherAssignmentDTO) -> GroupTeacherAssignmentResponse:
    return GroupTeacherAssignmentResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        group_id=dto.group_id,
        teacher_id=dto.teacher_id,
        role=AssignmentRole(dto.role),
        effective_from=dto.effective_from,
        effective_to=dto.effective_to,
        notes=dto.notes,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _repo(
    db: Session, tenant_id: str
) -> SqlAlchemyGroupTeacherAssignmentRepository:
    return SqlAlchemyGroupTeacherAssignmentRepository(db, tenant_id=tenant_id)


def _validator(db: Session, tenant_id: str) -> _ReferenceValidator:
    """Tenant-scoped cross-BC probes (R13/R14).

    ``subjects`` is passed as ``None`` on purpose: this slice never validates
    a subject, because capability is not a precondition (GOV-11 §3). Wiring a
    subject repository here would be the first half of an eligibility rule no
    ratification establishes.
    """
    return _ReferenceValidator(
        SqlAlchemyTeacherRepository(db, tenant_id=tenant_id),
        SqlAlchemyGroupRepository(db, tenant_id=tenant_id),
        None,
    )


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (
        error.message if error is not None else "Operation failed"
    ) or "Operation failed"
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "INVALID_STATE":
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail
        )
    if code == "CONFLICT":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail
    )


def _run_command(handler, command) -> GroupTeacherAssignmentResponse:
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    if result.is_failure:
        raise _fail(result)
    return _to_response(result.unwrap())


def _run_query(handler, query):
    result = handler.handle(query)
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe_group_owned(db: Session, group_id: str, tenant_id: str) -> None:
    """ID-008A F4 pattern: cross-tenant access is 403, not 404."""
    if _group_repo_scoped(db, tenant_id).exists_by_id(GroupId(group_id)):
        return
    if SqlAlchemyGroupRepository(db).exists_by_id(GroupId(group_id)):
        raise ForbiddenHTTP("You do not have access to this group")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Group not found"
    )


def _group_repo_scoped(db: Session, tenant_id: str) -> SqlAlchemyGroupRepository:
    return SqlAlchemyGroupRepository(db, tenant_id=tenant_id)


def _probe_teacher_owned(db: Session, teacher_id: str, tenant_id: str) -> None:
    """ID-008A F4 parity for the teacher-scoped read.

    Existence only — no teacher field is read, returned or logged here, so
    the probe cannot become a teacher-record read for a caller who holds
    ``groups.view`` without ``teachers.view`` (GOV-11 §4.4, R8).
    """
    entity = SqlAlchemyTeacherRepository(db).get_by_id(TeacherId(teacher_id))
    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Teacher not found"
        )
    if entity.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this teacher")


def _probe_assignment_owned(
    db: Session, assignment_id: str, group_id: str, tenant_id: str
):
    """403 cross-tenant / 404 missing, plus path consistency.

    An assignment that belongs to a different group than the one in the path
    is 404: the group owns the assignment (BD-005), so the pair must agree.
    """
    probe = SqlAlchemyGroupTeacherAssignmentRepository(db)
    entity = probe.get_by_id(GroupTeacherAssignmentId(assignment_id))
    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found"
        )
    if entity.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this assignment")
    if entity.group_id != group_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment does not belong to this group",
        )
    return entity


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get(
    "/groups/{group_id}/teachers",
    response_model=list[GroupTeacherAssignmentResponse],
)
def list_group_teachers(
    group_id: str,
    current_user=Depends(require_permission("groups.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(
        default=20, ge=1, le=100,
        description="Pilot pagination: max rows (ADR-043)",
    ),
    offset: int = Query(
        default=0, ge=0, description="Pilot pagination: row offset (ADR-043)"
    ),
):
    """"Who teaches Group A?" — the acceptance target of GOV-11 §4.6.

    Returns the group's assignment history, open intervals included: a closed
    interval is not noise, it is the answer to "who taught it before?" (R4).
    """
    _probe_group_owned(db, group_id, tenant_id)
    dtos = _run_query(
        ListGroupAssignmentsHandler(_repo(db, tenant_id)),
        ListGroupAssignmentsQuery(tenant_id=tenant_id, group_id=group_id),
    )
    return [_to_response(d) for d in dtos[offset : offset + limit]]


@router.post(
    "/groups/{group_id}/teachers",
    response_model=GroupTeacherAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_group_teacher(
    group_id: str,
    data: AssignGroupTeacherRequest,
    current_user=Depends(require_permission("groups.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Assign a teacher to this group in a role over an interval.

    ``groups.update`` — not ``teaching.update`` (GOV-11 §2 A). The single
    active PRIMARY rule (R12) is enforced by the handler and surfaces as 409.
    Capability is not consulted (GOV-11 §3).
    """
    _probe_group_owned(db, group_id, tenant_id)
    return _run_command(
        AssignGroupTeacherHandler(
            _repo(db, tenant_id),
            SessionUnitOfWork(db),
            _validator(db, tenant_id),
        ),
        AssignGroupTeacherCommand(
            tenant_id=tenant_id,
            group_id=group_id,
            teacher_id=data.teacher_id,
            effective_from=data.effective_from,
            effective_to=data.effective_to,
            role=data.role.value,
            notes=data.notes,
        ),
    )


@router.post(
    "/groups/{group_id}/teachers/{assignment_id}/end",
    response_model=GroupTeacherAssignmentResponse,
)
def end_group_teacher_assignment(
    group_id: str,
    assignment_id: str,
    data: EndGroupTeacherAssignmentRequest,
    current_user=Depends(require_permission("groups.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """Unassign = close the interval (R4/R5, GOV-11 §4.1).

    There is no DELETE anywhere in this slice. Closing an interval preserves
    what was true: the row keeps its ``effective_from``, gains an
    ``effective_to``, and the group's next teacher is a NEW row. Closing an
    already-closed interval is a 400 — history is not re-closed.
    """
    _probe_group_owned(db, group_id, tenant_id)
    _probe_assignment_owned(db, assignment_id, group_id, tenant_id)
    return _run_command(
        EndGroupTeacherAssignmentHandler(
            _repo(db, tenant_id), SessionUnitOfWork(db)
        ),
        EndGroupTeacherAssignmentCommand(
            tenant_id=tenant_id,
            assignment_id=assignment_id,
            effective_to=data.effective_to,
        ),
    )


@router.get(
    "/teachers/{teacher_id}/groups",
    response_model=list[GroupTeacherAssignmentResponse],
)
def list_teacher_groups(
    teacher_id: str,
    current_user=Depends(require_permission("groups.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(
        default=20, ge=1, le=100,
        description="Pilot pagination: max rows (ADR-043)",
    ),
    offset: int = Query(
        default=0, ge=0, description="Pilot pagination: row offset (ADR-043)"
    ),
):
    """The same Group-owned relation read from the teacher's side.

    Gated on ``groups.view`` (GOV-11 §2): this is group data, and the gate
    does not move because the path starts with ``/teachers``. It is NOT a
    teacher-scoped view of the tenant — R8 keeps T-6 MISSING, so nothing
    here filters by "the caller's own" groups.
    """
    _probe_teacher_owned(db, teacher_id, tenant_id)
    dtos = _run_query(
        ListGroupAssignmentsHandler(_repo(db, tenant_id)),
        ListGroupAssignmentsQuery(tenant_id=tenant_id, teacher_id=teacher_id),
    )
    return [_to_response(d) for d in dtos[offset : offset + limit]]
