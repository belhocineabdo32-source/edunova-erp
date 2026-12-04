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

ACT-26 (ADR-037 §18, Amendment A1) adds 9 guardian endpoints to this same
router, gated by the *same three* permission codes — §18.9 authorizes **zero
new permission codes** and §18.8 forbids a ``guardians.*`` family:

  POST   /guardians                                  (students.create)
  GET    /guardians[/?q=]                            (students.view)
  GET    /guardians/{guardian_id}                    (students.view)
  PUT    /guardians/{guardian_id}                    (students.update)
  GET    /guardians/{guardian_id}/students           (students.view)
  GET    /students/{student_id}/guardians            (students.view)
  POST   /students/{student_id}/guardians            (students.update)
  DELETE /students/{student_id}/guardians/{gid}      (students.update)
  GET    /students/{student_id}/siblings             (students.view)

The one DELETE removes a **link row** (§18.5's single authorized physical
delete) under ``students.update``, because §18.9 rules unlinking "an update to
the student's guardian set, deliberately not a delete code". ``DELETE
/students/{student_id}`` remains un-routed and there is no DELETE on
``/guardians/{id}`` at all (§18.10 item 2 — an unlinked guardian is retained).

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
    LinkGuardianToStudentCommand,
    RegisterGuardianCommand,
    UnlinkGuardianFromStudentCommand,
    UpdateGuardianCommand,
    UpdateStudentCommand,
)
from app.application.student.dtos import (
    GuardianDTO,
    StudentDTO,
    StudentGuardianDTO,
)
from app.application.student.handlers import (
    CreateStudentHandler,
    GetGuardianByIdHandler,
    GetStudentByIdHandler,
    LinkGuardianToStudentHandler,
    ListGuardiansHandler,
    ListGuardianStudentsHandler,
    ListSiblingsHandler,
    ListStudentGuardiansHandler,
    RegisterGuardianHandler,
    SearchGuardiansHandler,
    SearchStudentsHandler,
    UnlinkGuardianFromStudentHandler,
    UpdateGuardianHandler,
    UpdateStudentHandler,
)
from app.application.student.queries import (
    GetGuardianByIdQuery,
    GetStudentByIdQuery,
    ListGuardianStudentsQuery,
    ListGuardiansQuery,
    ListSiblingsQuery,
    ListStudentGuardiansQuery,
    SearchGuardiansQuery,
    SearchStudentsQuery,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.domains.student.entities.student import Gender
from app.domains.student.identifiers import GuardianId, StudentId
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship as DomainGuardianRelationship,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.identifier.identifier_sequence_repository import (
    IdentifierSequenceRepository,
)
from app.infrastructure.persistence.student.guardian_repository import (
    SqlAlchemyGuardianRepository,
)
from app.infrastructure.persistence.student.student_guardian_repository import (
    SqlAlchemyStudentGuardianRepository,
)
from app.infrastructure.persistence.student.student_repository import (
    SqlAlchemyStudentRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.application.identifier.sequence_service import IdentifierSequenceService
from app.schemas.guardian import (
    GuardianCreate,
    GuardianRelationship as GuardianRelationshipSchema,
    GuardianResponse,
    GuardianUpdate,
    StudentGuardianLinkCreate,
    StudentGuardianResponse,
)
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
        legacy_source_code=dto.legacy_source_code,
        first_name=dto.first_name,
        last_name=dto.last_name,
        first_name_ar=dto.first_name_ar,
        last_name_ar=dto.last_name_ar,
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
# ACT-26 guardian adapters — ADR-037 §18 (Amendment A1)
#
# Guardians live on the **Students** surface: §18.9 authorizes **zero new
# permission codes**, so every guardian edge below is gated by
# ``students.view`` / ``students.create`` / ``students.update`` and nothing
# else. There is no ``guardians.*`` family, and §18.8 forbids one.
# ---------------------------------------------------------------------------


def _guardian_repo(db: Session, tenant_id: str) -> SqlAlchemyGuardianRepository:
    return SqlAlchemyGuardianRepository(db, tenant_id=tenant_id)


def _link_repo(
    db: Session, tenant_id: str
) -> SqlAlchemyStudentGuardianRepository:
    return SqlAlchemyStudentGuardianRepository(db, tenant_id=tenant_id)


def _current_user_id(current_user: ICurrentUser) -> str | None:
    return (
        current_user.user_id.value if current_user.user_id is not None else None
    )


def _to_guardian_response(dto: GuardianDTO) -> GuardianResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027 zero
    translation); the ``version`` ConcurrencyToken is **not exposed**
    (§18.9, ADR-028 P4); no ``email`` exists to expose (R-9)."""
    return GuardianResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        full_name=dto.full_name,
        full_name_ar=dto.full_name_ar,
        phone=dto.phone,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _to_student_guardian_response(
    dto: StudentGuardianDTO,
) -> StudentGuardianResponse:
    """The link with its guardian composed in — a read composition, never a
    stored snapshot (ADR-033 R-4). ``relationship`` carries the PG name-token
    verbatim (R-8), and no ``is_primary``/ordinal accompanies it (§18.10
    item 4)."""
    return StudentGuardianResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        student_id=dto.student_id,
        guardian_id=dto.guardian_id,
        relationship=GuardianRelationshipSchema(dto.relationship),
        guardian=(
            _to_guardian_response(dto.guardian)
            if dto.guardian is not None
            else None
        ),
        created_by=dto.created_by,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _probe_guardian_owned(
    db: Session, guardian_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe for a guardian: cross-tenant access is 403,
    never 404 and never data; a missing guardian stays 404 (parity)."""
    guardian = SqlAlchemyGuardianRepository(db).get_by_id(
        GuardianId(guardian_id)
    )
    if guardian is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Guardian not found",
        )
    if guardian.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this guardian")


# ---------------------------------------------------------------------------
# Endpoints (4; OpenAPI 85 paths — replaces the legacy 5-method surface)
# ---------------------------------------------------------------------------


@router.get("/students", response_model=list[StudentResponse])
def list_students(
    q: str | None = Query(
        default=None,
        min_length=1,
        description=(
            "CAP-01 server-side search: case-insensitive contains-match over "
            "first/last name (Latin and Arabic), student_code, phone and "
            "email. Omit it for the plain page."
        ),
    ),
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100, description="Pilot pagination: max rows (ADR-043)"),
    offset: int = Query(default=0, ge=0, description="Pilot pagination: row offset (ADR-043)"),
):
    """CAP-01 — the list read and the search read are one SQL page.

    Filtering and pagination are delegated to the repository: the statement
    carries the tenant predicate, the optional ``ILIKE`` disjunction and
    ``LIMIT``/``OFFSET``, so no request materializes the tenant's students
    to slice them in Python. ``tenant_id`` is resolved from the
    authenticated principal only (``get_current_tenant``) — a client can
    never widen the scope — and the gate stays ``students.view``.

    **Several rows are a valid answer.** No ranking, no relevance score, no
    normalisation, no fuzzy matching, no de-duplication and no merge; an
    empty ``q`` is rejected by validation (``min_length=1``), matching
    ``GET /guardians``. ``StudentResponse`` is unchanged."""
    dtos = _run_query(
        SearchStudentsHandler(_student_repo(db, tenant_id)),
        SearchStudentsQuery(
            tenant_id=tenant_id, term=q, limit=limit, offset=offset
        ),
    )
    return [_to_student_response(d) for d in dtos]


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
    the create DTO carries no ``status``). RATIFIED identifier system:
    the canonical ``STU-YYYY-NNNNNN`` is always generated server-side;
    a client-provided ``student_code`` is preserved as
    ``legacy_source_code`` and can never override the generated code."""
    repo = _student_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    generated = IdentifierSequenceService(
        IdentifierSequenceRepository(db)
    ).next_student_code(tenant_id)
    return _to_student_response(
        _run_command(
            CreateStudentHandler(repo, uow, publisher),
            CreateStudentCommand(
                tenant_id=tenant_id,
                student_code=generated,
                legacy_source_code=(data.student_code or None),
                first_name=data.first_name,
                last_name=data.last_name,
                first_name_ar=data.first_name_ar,
                last_name_ar=data.last_name_ar,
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
                first_name_ar=data.first_name_ar,
                last_name_ar=data.last_name_ar,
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


# ---------------------------------------------------------------------------
# ACT-26 guardian endpoints (9) — ADR-037 §18 (Amendment A1)
#
#   POST   /guardians                                   (students.create)
#   GET    /guardians?q=…                               (students.view)
#   GET    /guardians/{guardian_id}                     (students.view)
#   PUT    /guardians/{guardian_id}                     (students.update)
#   GET    /guardians/{guardian_id}/students            (students.view)
#   GET    /students/{student_id}/guardians             (students.view)
#   POST   /students/{student_id}/guardians             (students.update)
#   DELETE /students/{student_id}/guardians/{gid}       (students.update)
#   GET    /students/{student_id}/siblings              (students.view)
#
# **Zero new permission codes** (§18.9). The DELETE above removes the *link
# row* — §18.5's single authorized physical delete — and is gated by
# ``students.update`` because §18.9 rules unlinking "an update to the
# student's guardian set, deliberately not a delete code". ``students.delete``
# still does not exist and ``DELETE /students/{student_id}`` stays un-routed
# (405, ADR-037 R-1). There is **no DELETE on /guardians/{id}**: §18.10 item 2
# leaves guardian deletion undecided, so an unlinked guardian row is retained.
# ---------------------------------------------------------------------------


@router.post(
    "/guardians",
    response_model=GuardianResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def register_guardian(
    data: GuardianCreate,
    current_user: ICurrentUser = Depends(require_permission("students.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """``RegisterGuardian`` (§18.8). **No duplicate check runs** — §18.5
    authorizes no unique constraint ("two guardians may share a name and a
    phone") and §18.10 item 1 withholds every matching rule. Reuse is the
    operator's decision, taken against ``GET /guardians?q=`` first; this
    endpoint never refuses a second row for what may be the same person, and
    never merges."""
    return _to_guardian_response(
        _run_command(
            RegisterGuardianHandler(
                _guardian_repo(db, tenant_id),
                SessionUnitOfWork(db),
                InMemoryEventPublisher(),
            ),
            RegisterGuardianCommand(
                tenant_id=tenant_id,
                full_name=data.full_name,
                full_name_ar=data.full_name_ar,
                phone=data.phone,
            ),
        )
    )


@router.get("/guardians", response_model=list[GuardianResponse])
def list_or_search_guardians(
    q: str | None = Query(
        default=None,
        min_length=1,
        description=(
            "Search term (§18.10 item 1: several rows are a valid answer). "
            "Omit it to browse the tenant's guardians."
        ),
    ),
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int | None = Query(
        default=None,
        ge=1,
        le=100,
        description=(
            "Pilot pagination: max rows (ADR-043). Omit it for the default "
            "page — browse 20 (the platform page), search 50 (the search "
            "default). Bounds 1..100 when given."
        ),
    ),
    offset: int = Query(default=0, ge=0, description="Pilot pagination: row offset (ADR-043)"),
):
    """The browse read and the search read are one SQL page.

    ``q`` omitted — browse the tenant's guardians through
    ``GuardianRepository.list_by_tenant`` (newest first, ``created_at``
    desc + ``id`` asc), the Students limit/offset convention (ADR-043):
    the statement carries the tenant predicate and ``LIMIT``/``OFFSET``,
    so no request materializes the tenant's guardians to slice them in
    Python. ``q`` given — the search-and-reuse read unchanged (§4.3
    capability row): **several rows are a valid answer** (§18.10 item 1),
    no normalisation, no fuzzy matching, no ranking, no merge edge. An
    empty ``q`` is rejected by validation (``min_length=1``), matching
    ``GET /students``. ``GuardianResponse`` is unchanged — no counts, no
    pagination metadata. An explicit ``limit`` always wins; when it is
    omitted the page is 20 for the browse read (ADR-043) and 50 for the
    search read (its historical default)."""
    # One wire parameter, two defaults. ``None`` marks an omitted ``limit``
    # (an explicit value is always forwarded verbatim).
    if limit is None:
        limit = 50 if q is not None else 20
    if q is None:
        dtos = _run_query(
            ListGuardiansHandler(_guardian_repo(db, tenant_id)),
            ListGuardiansQuery(
                tenant_id=tenant_id, limit=limit, offset=offset
            ),
        )
    else:
        dtos = _run_query(
            SearchGuardiansHandler(_guardian_repo(db, tenant_id)),
            SearchGuardiansQuery(tenant_id=tenant_id, term=q, limit=limit),
        )
    return [_to_guardian_response(d) for d in dtos]


@router.get("/guardians/{guardian_id}", response_model=GuardianResponse)
def get_guardian(
    guardian_id: str,
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_guardian_owned(db, guardian_id, tenant_id)
    return _to_guardian_response(
        _run_query(
            GetGuardianByIdHandler(_guardian_repo(db, tenant_id)),
            GetGuardianByIdQuery(
                tenant_id=tenant_id, guardian_id=guardian_id
            ),
        )
    )


@router.put("/guardians/{guardian_id}", response_model=GuardianResponse)
def update_guardian(
    guardian_id: str,
    data: GuardianUpdate,
    current_user: ICurrentUser = Depends(require_permission("students.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """``UpdateGuardian`` (§18.8) — the three editable columns, omitted means
    unchanged. **Nothing propagates**: ``students.guardian_name`` and
    ``students.guardian_phone`` are left exactly as they are, in both
    directions, because §18.6 forbids code that synchronises the free-text
    columns with the guardian record. There is no status edge (a guardian has
    no lifecycle) and no delete edge (§18.10 item 2)."""
    _probe_guardian_owned(db, guardian_id, tenant_id)
    return _to_guardian_response(
        _run_command(
            UpdateGuardianHandler(
                _guardian_repo(db, tenant_id),
                SessionUnitOfWork(db),
                InMemoryEventPublisher(),
            ),
            UpdateGuardianCommand(
                tenant_id=tenant_id,
                guardian_id=guardian_id,
                full_name=data.full_name,
                full_name_ar=data.full_name_ar,
                phone=data.phone,
            ),
        )
    )


@router.get(
    "/guardians/{guardian_id}/students",
    response_model=list[StudentGuardianResponse],
)
def list_guardian_students(
    guardian_id: str,
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """**One guardian, many students** — the direction §18.6 says a
    ``parent_id`` column could not have expressed ("a column cannot express
    two guardians for one student or one guardian for many students")."""
    _probe_guardian_owned(db, guardian_id, tenant_id)
    dtos = _run_query(
        ListGuardianStudentsHandler(
            _link_repo(db, tenant_id), _guardian_repo(db, tenant_id)
        ),
        ListGuardianStudentsQuery(
            tenant_id=tenant_id, guardian_id=guardian_id
        ),
    )
    return [_to_student_guardian_response(d) for d in dtos]


@router.get(
    "/students/{student_id}/guardians",
    response_model=list[StudentGuardianResponse],
)
def list_student_guardians(
    student_id: str,
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """**One student, many guardians** — the other direction of §18.2
    ruling 2. The list **has no first**: §18.10 item 4 leaves a primary
    guardian, an emergency contact and pickup authority undecided, so position
    in this array carries no meaning."""
    _probe_student_owned(db, student_id, tenant_id)
    dtos = _run_query(
        ListStudentGuardiansHandler(
            _link_repo(db, tenant_id),
            _guardian_repo(db, tenant_id),
            _student_repo(db, tenant_id),
        ),
        ListStudentGuardiansQuery(tenant_id=tenant_id, student_id=student_id),
    )
    return [_to_student_guardian_response(d) for d in dtos]


@router.post(
    "/students/{student_id}/guardians",
    response_model=StudentGuardianResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def link_guardian_to_student(
    student_id: str,
    data: StudentGuardianLinkCreate,
    current_user: ICurrentUser = Depends(require_permission("students.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """``LinkGuardianToStudent`` (§18.8) — gated by ``students.update``
    (§18.9: linking is an update to the student's guardian set).

    Both sides are resolved through tenant-scoped repositories, so a
    cross-tenant link is impossible by construction. Re-linking an existing
    pair follows §18.5's key/attribute distinction — "the relationship kind is
    an *attribute* of the pair, not part of its key" — so the same
    ``relationship`` is a **409** and a different one is the authorized
    in-place correction (UPDATE, never a second row)."""
    _probe_student_owned(db, student_id, tenant_id)
    return _to_student_guardian_response(
        _run_command(
            LinkGuardianToStudentHandler(
                _link_repo(db, tenant_id),
                _guardian_repo(db, tenant_id),
                _student_repo(db, tenant_id),
                SessionUnitOfWork(db),
                InMemoryEventPublisher(),
            ),
            LinkGuardianToStudentCommand(
                tenant_id=tenant_id,
                student_id=student_id,
                guardian_id=data.guardian_id,
                relationship=DomainGuardianRelationship(
                    data.relationship.value
                ),
                created_by=_current_user_id(current_user),
            ),
        )
    )


@router.delete(
    "/students/{student_id}/guardians/{guardian_id}",
    status_code=http_status.HTTP_204_NO_CONTENT,
)
def unlink_guardian_from_student(
    student_id: str,
    guardian_id: str,
    current_user: ICurrentUser = Depends(require_permission("students.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """``UnlinkGuardianFromStudent`` (§18.8) — gated by ``students.update``,
    **not** by a delete code: §18.9 rules unlinking "an update to the student's
    guardian set, deliberately not a delete code", and ``students.delete``
    does not exist (ADR-037 R-1).

    The **link row** is physically deleted — §18.5's single authorized physical
    delete. **The guardian row survives**: §18.10 item 2 leaves guardian
    deletion undecided, so there is no cascade and no orphan cleanup, and a
    guardian with zero links is a valid row. A pair that is not linked is a
    404."""
    _probe_student_owned(db, student_id, tenant_id)
    _run_command(
        UnlinkGuardianFromStudentHandler(
            _link_repo(db, tenant_id),
            SessionUnitOfWork(db),
            InMemoryEventPublisher(),
        ),
        UnlinkGuardianFromStudentCommand(
            tenant_id=tenant_id,
            student_id=student_id,
            guardian_id=guardian_id,
        ),
    )
    return None


@router.get(
    "/students/{student_id}/siblings", response_model=list[StudentResponse]
)
def list_siblings(
    student_id: str,
    current_user: ICurrentUser = Depends(require_permission("students.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """**The sibling derivation of §18.6** — "a read over
    ``student_guardians``: the students sharing a ``guardian_id`` within the
    tenant. No ``Sibling`` entity, no ``siblings`` table, no ``family_id``, no
    stored count, no cached sibling list."

    Recomputed on every call. The answer is ordinary ``StudentResponse`` rows,
    so no sibling type reaches the boundary, and nothing groups them under a
    family name because no family object exists to name. **Nothing financial
    follows** (§18.7): family billing and the sibling discount remain
    NOT_DECIDED (OD-8, GOV-10), so this endpoint returns structure and stops
    there."""
    _probe_student_owned(db, student_id, tenant_id)
    dtos = _run_query(
        ListSiblingsHandler(
            _link_repo(db, tenant_id), _student_repo(db, tenant_id)
        ),
        ListSiblingsQuery(tenant_id=tenant_id, student_id=student_id),
    )
    return [_to_student_response(d) for d in dtos]