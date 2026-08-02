from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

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
from app.schemas.teacher import (
    TeacherCreate,
    TeacherListResponse,
    TeacherResponse,
    TeacherUpdate,
)
from app.services.teacher_service import TeacherService

router = APIRouter(
    prefix="/teachers",
    tags=["Teachers"],
)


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
    """Provision a teacher through Identity (ID-008 Phase 2).

    Identity owns credentials and roles: the payload password is hashed at the
    API boundary, the identity user is created (PENDING) and activated, and the
    Teacher role is assigned with tenant membership (ADR-027 §4). The business
    aggregate keeps its legacy FK anchor row; nothing authenticates against it.
    """
    service = TeacherService(db)

    # Identity owns global email uniqueness (ADR-027).
    if user_repo.exists_by_email(Email(value=str(data.email))):
        raise HTTPException(
            status_code=409,
            detail={"code": "DUPLICATE_EMAIL", "message": "Email already registered in Identity"},
        )

    if service.teacher_repo.get_by_employee_code(data.employee_code):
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

    return service.create(
        tenant_id,
        data,
    )


@router.get("/{teacher_id}", response_model=TeacherResponse)
def get_teacher(
    teacher_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.view")),
    tenant_id: str = Depends(get_current_tenant),
):

    service = TeacherService(db)

    teacher = service.get_owned(teacher_id, tenant_id)

    if teacher is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher not found",
        )

    return service.to_response(teacher)


@router.get("/", response_model=TeacherListResponse)
def list_teachers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.view")),
    tenant_id: str = Depends(get_current_tenant),
):

    service = TeacherService(db)

    return service.list(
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

    service = TeacherService(db)

    teacher = service.get_owned(teacher_id, tenant_id)

    if teacher is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher not found",
        )

    return service.update(
        teacher,
        data,
    )


@router.delete("/{teacher_id}")
def delete_teacher(
    teacher_id: str,
    db: Session = Depends(get_db),
    current_user: ICurrentUser = Depends(require_permission("teachers.delete")),
    tenant_id: str = Depends(get_current_tenant),
):

    service = TeacherService(db)

    teacher = service.get_owned(teacher_id, tenant_id)

    if teacher is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher not found",
        )

    service.delete(teacher)

    return {"message": "Teacher deleted successfully"}