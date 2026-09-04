"""Teachers API — Teacher bounded context (BCMP-015, ADR-041).

Mounted modernization of the legacy router (TECH-004 adapter boundary)
onto the certified BC architecture (classes/students/academic_years/
subjects + TECH-003/TECH-004 precedent). Adds 4 ratified endpoints
(NO DELETE — RT-1: hard DELETE retired; deactivation replaces delete
through PUT ``is_active=false``):

  GET  /teachers/                   (teachers.view)
  POST /teachers/                   (teachers.create)
  GET  /teachers/{teacher_id}       (teachers.view + ownership probe)
  PUT  /teachers/{teacher_id}       (teachers.update + ownership probe)

Ratified lifecycle (ADR-041 RT-1…RT-6):

  * PUT ``is_active=false`` -> soft-terminal deactivation: the EXISTING
    Identity suspension machinery (DeactivateUserCommand -> SUSPENDED +
    credentials deactivated + auth blocked, RT-2) is coordinated by the
    UpdateTeacherHandler FIRST, then the authoritative business boolean
    flips (RT-6 reporting). Fail-closed order.
  * PUT ``is_active=true`` -> SAME-RECORD reactivation (RT-5): the
    business boolean flips first, then ``User.reactivate()`` (SUSPENDED
    -> ACTIVE + credentials restored — no re-provisioning, no forced
    password reset).
  * ``inactive -> inactive`` edits -> 400 (no status machine, RT-8).
  * DELETE un-routed -> 405 Method Not Allowed (``teachers.delete``
    removed from the seed — canonical 94 -> 92).

Patterns (BCMP-005…012 precedent):
  * every endpoint permission-gated (``teachers.view/create/update``)
  * tenant-scoped repositories (ADR-027) + ownership probes:
    cross-tenant access is 403 (ID-008A F4), never 404, never data;
    missing -> 404 (parity)
  * error mapping: NOT_FOUND->404, VALIDATION->400 (``inactive ->
    inactive``), CONFLICT->409 (employee-code uniqueness; identity
    principal invariant)
  * Identity owns provisioning: POST runs the certified ID-008 chain
    (CreateUser -> Activate -> AssignRole('Teacher', tenant)) — exactly
    ONE identity principal per teacher; the legacy ``users`` row is
    created by the slim anchor adapter as the IDENTITY/LEGACY ANCHOR
    (RT-4 — retained verbatim; sentinel hash, nothing authenticates
    against it); the application layer then persists the Teacher row in
    the same transaction (exactly ONE anchor + ONE teacher row).
  * ``version`` never exposed (ADR-028 P4); response shape legacy-parity
    (ADR-041 §9).

OpenAPI: the legacy 5-method teachers surface (incl. DELETE) is replaced
by the 4 ratified methods — paths unchanged at 89; methods 118 -> 117.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from math import ceil
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as http_status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_activate_user_handler,
    get_assign_role_handler,
    get_create_user_handler,
    get_current_tenant,
    get_deactivate_user_handler,
    get_password_hasher,
    get_reactivate_user_handler,
    get_role_repository,
    get_user_repository,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.identity.commands import (
    ActivateUserCommand,
    AssignRoleCommand,
    CreateUserCommand,
)
from app.application.identity.handlers import (
    ActivateUserHandler,
    AssignRoleHandler,
    CreateUserHandler,
    DeactivateUserHandler,
    ReactivateUserHandler,
)
from app.application.teachers.commands import (
    CreateTeacherCommand,
    UpdateTeacherCommand,
)
from app.application.teachers.dtos import TeacherDTO
from app.application.teachers.handlers import (
    CreateTeacherHandler,
    GetTeacherByIdHandler,
    ListTeachersHandler,
    UpdateTeacherHandler,
)
from app.application.teachers.queries import (
    GetTeacherByIdQuery,
    ListTeachersQuery,
)
from app.db.session import get_db
from app.domains.identity.repositories.identity_repositories import (
    IRoleRepository,
    IUserRepository,
)
from app.domains.identity.value_objects.email import Email
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.domains.teachers.identifiers import TeacherId
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.teachers.teacher_repository import (
    SqlAlchemyTeacherRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.user import LEGACY_AUTH_DISABLED_HASH, User
from app.schemas.teacher import (
    TeacherCreate,
    TeacherListResponse,
    TeacherResponse,
    TeacherUpdate,
)

router = APIRouter(
    prefix="/teachers",
    tags=["Teachers"],
)

# OWNER DECISION D-3B — the canonical compensation-read permission. Holding
# ``teachers.view`` does NOT imply it; the salary field is stripped from
# every teacher response unless the authenticated principal holds this code.
COMPENSATION_VIEW_CODE = "teachers.compensation.view"


def _can_view_compensation(current_user: ICurrentUser) -> bool:
    """D-3B gate — ordinary permission check on the authenticated principal.

    ``has_permission`` is True for a system principal (BR-AUTHZ-07 super_admin
    bypass) and otherwise iff the login-time claims snapshot enumerates
    ``teachers.compensation.view`` (School Admin does during the transition;
    Teacher/Receptionist do not). NO role-name branch — the boundary reads a
    permission, never a role.
    """
    return current_user.has_permission(COMPENSATION_VIEW_CODE)


class _TeacherAnchor:
    """Legacy anchor persistence for the Teacher table (TECH-004, BCMP-015).

    Retired-layer replacement scoped to this router — now reduced to the
    IDENTITY/LEGACY ANCHOR only (ADR-041 RT-4): the ``users`` row that
    satisfies the legacy ``teachers.user_id`` FK and the NOT NULL
    ``password_hash`` column (non-verifiable sentinel). Nothing
    authenticates against it (Identity owns credentials); the Teacher
    row itself is persisted by the application layer (single-writer,
    RT-6).
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def anchor_user_email_exists(self, email: str) -> bool:
        """Legacy anchor-table dup check (mirrors the retired service).

        The Identity email gate runs first in the router; this guard keeps
        the anchor table's own UNIQUE invariant visible as a 409 instead of
        a raw IntegrityError in the legacy-only corner.
        """
        return (
            self.db.query(User).filter(User.email == str(email)).first()
            is not None
        )

    def create_anchor_user(
        self,
        school_id: str,
        data: TeacherCreate,
    ) -> User:
        """Create ONLY the legacy ``users`` anchor row (RT-4 — retained).

        Identity was already provisioned by the router. The row is
        flushed (id needed for the teacher FK); the Teacher row is
        persisted by the CreateTeacherHandler in the SAME transaction
        (single commit — exactly ONE anchor + ONE teacher row).
        """
        user = User(
            school_id=school_id,
            first_name=data.first_name,
            last_name=data.last_name,
            email=str(data.email),
            phone=data.phone,
            password_hash=LEGACY_AUTH_DISABLED_HASH,
            is_active=True,
        )
        self.db.add(user)
        self.db.flush()
        return user


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------


def _to_teacher_response(
    dto: TeacherDTO, *, can_view_compensation: bool
) -> TeacherResponse:
    """Schema boundary — response shape legacy-parity (ADR-041 §9): the
    profile/business fields now come from the TEACHER row (RT-4/RT-6 —
    Teacher BC owns the profile representation; ``is_active`` is the
    authoritative reporting source); ``user_id`` stays the legacy anchor
    FK; no ``version`` exposed (ADR-028 P4). ``salary`` is normalized to
    the legacy 2-decimal display (Numeric(10,2) parity — sqlite lacks
    the PG scale, so the boundary re-quantizes).

    OWNER DECISION D-3B (salary protection): ``salary`` is COMPENSATION.
    The backend is the security boundary — the field is emitted as
    ``None`` unless the caller holds ``teachers.compensation.view``
    (``teachers.view`` alone no longer exposes it). super_admin enumerates
    that code (BR-AUTHZ-07 aside) and School Admin holds it during the
    transition; Teacher/Receptionist do not. The gate is an ordinary
    permission check on the authenticated principal — NO role-name branch.
    """
    salary = dto.salary if can_view_compensation else None
    if salary is not None:
        salary = salary.quantize(Decimal("0.01"))
    return TeacherResponse(
        id=dto.id,
        user_id=dto.user_id,
        employee_code=dto.employee_code,
        first_name=dto.first_name,
        last_name=dto.last_name,
        email=dto.email,
        phone=dto.phone,
        specialization=dto.specialization,
        qualification=dto.qualification,
        hire_date=dto.hire_date,
        salary=salary,
        is_active=dto.is_active,
        # ``created_at`` is NOT NULL in storage (legacy schema); the DTO
        # mirrors the nullable-typed precedent — the fallback is
        # unreachable in practice.
        created_at=dto.created_at or datetime.now(UTC),
    )


def _teacher_repo(db: Session, tenant_id: str):
    return SqlAlchemyTeacherRepository(db, tenant_id=tenant_id)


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


def _probe_teacher_owned(
    db: Session, teacher_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe: cross-tenant access to a teacher is 403,
    never 404, never data; a missing teacher stays 404 (parity)."""
    entity = SqlAlchemyTeacherRepository(db).get_by_id(TeacherId(teacher_id))
    if entity is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Teacher not found",
        )
    if entity.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this teacher")


# ---------------------------------------------------------------------------
# Endpoints (4; OpenAPI 89 paths / 117 methods — replaces the legacy
# 5-method surface; DELETE un-routed -> 405)
# ---------------------------------------------------------------------------


@router.post("/", response_model=TeacherResponse)
def create_teacher(
    data: TeacherCreate,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.create")),
    tenant_id: str = Depends(get_current_tenant),
    user_repo: IUserRepository = Depends(get_user_repository),
    role_repo: IRoleRepository = Depends(get_role_repository),
    create_user_handler: CreateUserHandler = Depends(get_create_user_handler),
    activate_user_handler: ActivateUserHandler = Depends(get_activate_user_handler),
    assign_role_handler: AssignRoleHandler = Depends(get_assign_role_handler),
):
    """Provision a teacher through Identity (ID-008 Phase 2, TECH-004;
    ADR-041 §7 — exactly ONE Identity principal + ONE legacy anchor +
    ONE Teacher row).

    Identity owns credentials, email uniqueness and roles: the payload
    password is hashed at the API boundary, the identity user is created
    (PENDING) and activated, and the Teacher role is assigned with
    tenant membership (ADR-027 §4). The legacy ``users`` row remains the
    FK anchor (RT-4); the application layer persists the Teacher row in
    the same transaction. Response 200 (legacy parity — the ratified
    contract change is DELETE retirement only).
    """
    anchor = _TeacherAnchor(db)

    # Identity owns global email uniqueness (ADR-027).
    if user_repo.exists_by_email(Email(value=str(data.email))):
        raise HTTPException(
            status_code=409,
            detail={"code": "DUPLICATE_EMAIL", "message": "Email already registered in Identity"},
        )

    # Tenant-scoped employee-code gate BEFORE any provisioning (legacy
    # contract: duplicate -> 409 DUPLICATE_EMPLOYEE_CODE with zero
    # identity rows created; dual-enforced by the application layer and
    # the pre-existing PG unique index).
    if _teacher_repo(db, tenant_id).find_by_employee_code(
        tenant_id, data.employee_code
    ) is not None:
        raise HTTPException(
            status_code=409,
            detail={"code": "DUPLICATE_EMPLOYEE_CODE", "message": "Employee code already exists"},
        )

    # Person -> Identity User with initial credential (hashed at the boundary).
    password_hash = str(get_password_hasher().hash(data.password))

    create_result = create_user_handler.handle(
        CreateUserCommand(
            email=str(data.email),
            password_hash=password_hash,
        )
    )
    if create_result.is_failure:
        failure = create_result.error_or_none()
        assert failure is not None
        if failure.code in ("DUPLICATE_EMAIL", "DUPLICATE_USERNAME"):
            raise HTTPException(
                status_code=409,
                detail={"code": "CONFLICT", "message": failure.message},
            )
        if failure.code == "VALIDATION_ERROR":
            raise HTTPException(
                status_code=422,
                detail={"code": "VALIDATION_ERROR", "message": failure.message},
            )
        raise HTTPException(
            status_code=400,
            detail={"code": failure.code, "message": failure.message},
        )
    user_dto = create_result.unwrap()

    # Activate so the teacher can authenticate (login gate).
    activate_result = activate_user_handler.handle(
        ActivateUserCommand(user_id=user_dto.id)
    )
    if activate_result.is_failure:
        failure = activate_result.error_or_none()
        assert failure is not None
        raise HTTPException(
            status_code=400,
            detail={"code": failure.code, "message": failure.message},
        )

    # Initial role assignment = tenant membership (ADR-027 §4).
    role = role_repo.get_by_name("Teacher")
    if role is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "ROLE_NOT_PROVISIONED",
                "message": "The 'Teacher' role is not provisioned in Identity — create it via POST /api/v1/roles before provisioning teachers",
            },
        )

    assign_result = assign_role_handler.handle(
        AssignRoleCommand(
            user_id=user_dto.id,
            role_id=str(role.id),
            tenant_id=tenant_id,
        )
    )
    if assign_result.is_failure:
        failure = assign_result.error_or_none()
        assert failure is not None
        if failure.code == "DUPLICATE_ASSIGNMENT":
            raise HTTPException(
                status_code=409,
                detail={"code": "CONFLICT", "message": failure.message},
            )
        raise HTTPException(
            status_code=400,
            detail={"code": failure.code, "message": failure.message},
        )

    # Legacy anchor-table guard (contract preserved from the retired layer).
    if anchor.anchor_user_email_exists(str(data.email)):
        raise HTTPException(
            status_code=409,
            detail={"code": "DUPLICATE_EMAIL", "message": "Email already exists"},
        )

    # Legacy anchor row (RT-4) — flushed; the Teacher row is persisted by
    # the application layer in the SAME transaction (single commit).
    user = anchor.create_anchor_user(tenant_id, data)

    repo = _teacher_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    dto = _run_command(
        CreateTeacherHandler(repo, uow, publisher),
        CreateTeacherCommand(
            tenant_id=tenant_id,
            user_id=str(user.id),
            employee_code=data.employee_code,
            first_name=data.first_name,
            last_name=data.last_name,
            email=str(data.email),
            phone=data.phone,
            specialization=data.specialization,
            qualification=data.qualification,
            hire_date=data.hire_date,
            salary=data.salary,
        ),
    )
    return _to_teacher_response(
        dto, can_view_compensation=_can_view_compensation(current_user)
    )


@router.get("/{teacher_id}", response_model=TeacherResponse)
def get_teacher(
    teacher_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.view")),
    tenant_id: str = Depends(get_current_tenant),
):
    _probe_teacher_owned(db, teacher_id, tenant_id)
    dto = _run_query(
        GetTeacherByIdHandler(_teacher_repo(db, tenant_id)),
        GetTeacherByIdQuery(tenant_id=tenant_id, teacher_id=teacher_id),
    )
    return _to_teacher_response(
        dto, can_view_compensation=_can_view_compensation(current_user)
    )


@router.get("/", response_model=TeacherListResponse)
def list_teachers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.view")),
    tenant_id: str = Depends(get_current_tenant),
):
    dtos, total = _run_query(
        ListTeachersHandler(_teacher_repo(db, tenant_id)),
        ListTeachersQuery(
            tenant_id=tenant_id,
            page=page,
            page_size=page_size,
            search=search,
        ),
    )
    can_view_compensation = _can_view_compensation(current_user)
    return TeacherListResponse(
        items=[
            _to_teacher_response(d, can_view_compensation=can_view_compensation)
            for d in dtos
        ],
        page=page,
        page_size=page_size,
        total=total,
        pages=ceil(total / page_size) if total else 0,
    )


@router.put("/{teacher_id}")
def update_teacher(
    teacher_id: str,
    data: TeacherUpdate,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.update")),
    tenant_id: str = Depends(get_current_tenant),
    deactivate_user_handler: DeactivateUserHandler = Depends(
        get_deactivate_user_handler
    ),
    reactivate_user_handler: ReactivateUserHandler = Depends(
        get_reactivate_user_handler
    ),
    identity_user_repo: IUserRepository = Depends(get_user_repository),
):
    """Field edits + the ratified lifecycle edge (RT-1…RT-6).

    PUT ``is_active=false`` deactivates (soft-terminal — replaces
    DELETE): the EXISTING Identity suspension machinery runs FIRST
    (SUSPENDED + credentials deactivated + auth blocked — RT-2), then
    the authoritative business boolean flips (RT-6). PUT
    ``is_active=true`` reactivates SAME-RECORD (RT-5): the business
    boolean flips first, then ``User.reactivate()`` (SUSPENDED -> ACTIVE
    + credentials restored — no re-provisioning, no forced password
    reset). Roles/membership are preserved and inert while SUSPENDED
    (RT-3). ``inactive -> inactive`` -> 400 (no status machine, RT-8);
    ``active -> active`` is a no-op.
    """
    _probe_teacher_owned(db, teacher_id, tenant_id)
    repo = _teacher_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    dto = _run_command(
        UpdateTeacherHandler(
            repo,
            uow,
            publisher,
            deactivate_user_handler,
            reactivate_user_handler,
            identity_user_repo,
        ),
        UpdateTeacherCommand(
            tenant_id=tenant_id,
            teacher_id=teacher_id,
            first_name=data.first_name,
            last_name=data.last_name,
            phone=data.phone,
            specialization=data.specialization,
            qualification=data.qualification,
            hire_date=data.hire_date,
            salary=data.salary,
            is_active=data.is_active,
        ),
    )
    return _to_teacher_response(
        dto, can_view_compensation=_can_view_compensation(current_user)
    )
