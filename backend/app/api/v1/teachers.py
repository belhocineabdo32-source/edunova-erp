"""Teachers API (TECH-004).

The legacy ``TeacherService``/``TeacherRepository`` runtime is retired; this
router implements the ratified behavior at the adapter boundary:

- Identity owns provisioning identity ``CreateUser -> Activate ->
  AssignRole('Teacher', tenant)`` (ID-008, ADR-027 §4) — one Identity user
  per POST, never a second one.
- The legacy ``users`` row remains only the required business FK anchor for
  the ``teachers`` table: it carries the profile fields (first/last/email/
  phone) that Identity does not model and satisfies the NOT NULL
  ``password_hash`` column with the non-verifiable sentinel
  (:data:`LEGACY_AUTH_DISABLED_HASH`). Nothing authenticates against it.
- API contract, DTOs, tenant isolation (cross-tenant -> 403 FORBIDDEN via
  ``users.school_id`` scope), duplicate gates and DELETE semantics are
  preserved exactly from the retired layer (R-02 resolved as contract
  preservation — recorded in TECH-004 implementation report).
"""

from math import ceil

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.api.v1.identity.dependencies import (
    get_activate_user_handler,
    get_assign_role_handler,
    get_create_user_handler,
    get_current_tenant,
    get_password_hasher,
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
)
from app.db.session import get_db
from app.domains.identity.repositories.identity_repositories import (
    IRoleRepository,
    IUserRepository,
)
from app.domains.identity.value_objects.email import Email
from app.domains.shared.current_user import ICurrentUser
from app.models.teacher import Teacher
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


class _TeacherAnchor:
    """Business anchor persistence for the Teacher table (TECH-004).

    Retired-layer replacement scoped to this router: joined user load,
    tenant-scoped queries (ID-008A F4), anchor-row creation and deletion.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def to_response(self, teacher: Teacher) -> TeacherResponse:
        """Response contract — profile fields come from the anchor row."""
        return TeacherResponse(
            id=teacher.id,
            user_id=teacher.user_id,
            employee_code=teacher.employee_code,
            first_name=teacher.user.first_name,
            last_name=teacher.user.last_name,
            email=teacher.user.email,
            phone=teacher.user.phone,
            specialization=teacher.specialization,
            qualification=teacher.qualification,
            hire_date=teacher.hire_date,
            salary=teacher.salary,
            is_active=teacher.user.is_active,
            created_at=teacher.created_at,
        )

    def has_employee_code(self, employee_code: str) -> bool:
        return (
            self.db.query(Teacher)
            .filter(Teacher.employee_code == employee_code)
            .first()
            is not None
        )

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

    def create_anchor(
        self,
        school_id: str,
        data: TeacherCreate,
    ) -> TeacherResponse:
        """Create the business anchor rows (legacy user + teacher).

        Identity was already provisioned by the router; this only appends
        the required business FK anchor.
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

        teacher = Teacher(
            user_id=user.id,
            employee_code=data.employee_code,
            specialization=data.specialization,
            qualification=data.qualification,
            hire_date=data.hire_date,
            salary=data.salary,
        )

        self.db.add(teacher)

        self.db.commit()

        self.db.refresh(teacher)

        return self.to_response(teacher)

    def get_owned(
        self,
        teacher_id: str,
        school_id: str,
    ) -> Teacher | None:
        """Fetch a teacher and enforce tenant ownership (ID-008A F4).

        Returns the teacher when it belongs to ``school_id``; raises 403 for
        cross-tenant access (the record exists in another tenant). Returns
        None when no such teacher exists.
        """
        teacher = (
            self.db.query(Teacher)
            .options(joinedload(Teacher.user))
            .filter(Teacher.id == teacher_id)
            .first()
        )
        if teacher is None:
            return None
        if teacher.user.school_id != school_id:
            raise ForbiddenHTTP("Cross-tenant teacher access is not permitted")
        return teacher

    def list_owned(
        self,
        page: int,
        page_size: int,
        search: str | None,
        school_id: str,
    ) -> TeacherListResponse:
        query = (
            self.db.query(Teacher)
            .options(joinedload(Teacher.user))
            .join(Teacher.user)
            .filter(User.school_id == school_id)
        )
        if search:
            query = query.filter(Teacher.employee_code.ilike(f"%{search}%"))
        total = query.count()
        teachers = (
            query.offset((page - 1) * page_size).limit(page_size).all()
        )
        return TeacherListResponse(
            items=[self.to_response(t) for t in teachers],
            page=page,
            page_size=page_size,
            total=total,
            pages=ceil(total / page_size) if total else 0,
        )

    def update(
        self,
        teacher: Teacher,
        data: TeacherUpdate,
    ) -> TeacherResponse:
        values = data.model_dump(exclude_unset=True)
        user_fields = {"first_name", "last_name", "phone", "is_active"}
        for key, value in values.items():
            if key in user_fields:
                setattr(teacher.user, key, value)
            else:
                setattr(teacher, key, value)
        self.db.commit()
        self.db.refresh(teacher)
        return self.to_response(teacher)

    def delete(
        self,
        teacher: Teacher,
    ) -> None:
        """Delete the business row + its legacy anchor row (R-02).

        The Identity principal and its Teacher membership are untouched:
        Identity owns identity lifecycle; business endpoints delete only
        business rows (ID-008). Contract preserved from the retired layer.
        """
        user = teacher.user
        self.db.delete(teacher)
        if user:
            self.db.delete(user)
        self.db.commit()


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
    """Provision a teacher through Identity (ID-008 Phase 2, TECH-004).

    Identity owns credentials and roles: the payload password is hashed at
    the API boundary, the identity user is created (PENDING) and activated,
    and the Teacher role is assigned with tenant membership (ADR-027 §4).
    The business aggregate keeps its legacy FK anchor row; nothing
    authenticates against it.
    """
    anchor = _TeacherAnchor(db)

    # Identity owns global email uniqueness (ADR-027).
    if user_repo.exists_by_email(Email(value=str(data.email))):
        raise HTTPException(
            status_code=409,
            detail={"code": "DUPLICATE_EMAIL", "message": "Email already registered in Identity"},
        )

    if anchor.has_employee_code(data.employee_code):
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

    return anchor.create_anchor(tenant_id, data)


@router.get("/{teacher_id}", response_model=TeacherResponse)
def get_teacher(
    teacher_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.view")),
    tenant_id: str = Depends(get_current_tenant),
):

    anchor = _TeacherAnchor(db)

    teacher = anchor.get_owned(teacher_id, tenant_id)

    if teacher is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher not found",
        )

    return anchor.to_response(teacher)


@router.get("/", response_model=TeacherListResponse)
def list_teachers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.view")),
    tenant_id: str = Depends(get_current_tenant),
):

    anchor = _TeacherAnchor(db)

    return anchor.list_owned(
        page=page,
        page_size=page_size,
        search=search,
        school_id=tenant_id,
    )


@router.put("/{teacher_id}")
def update_teacher(
    teacher_id: str,
    data: TeacherUpdate,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.update")),
    tenant_id: str = Depends(get_current_tenant),
):

    anchor = _TeacherAnchor(db)

    teacher = anchor.get_owned(teacher_id, tenant_id)

    if teacher is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher not found",
        )

    return anchor.update(teacher, data)


@router.delete("/{teacher_id}")
def delete_teacher(
    teacher_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.delete")),
    tenant_id: str = Depends(get_current_tenant),
):

    anchor = _TeacherAnchor(db)

    teacher = anchor.get_owned(teacher_id, tenant_id)

    if teacher is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher not found",
        )

    anchor.delete(teacher)

    return {"message": "Teacher deleted successfully"}