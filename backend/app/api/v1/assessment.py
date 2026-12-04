"""Assessment API — Assessment bounded context (BCMP-007, ADR-034).

Greenfield router (the island's fictional assessment pipeline had NO
production runtime counterpart — Discovery §4; nothing to bridge; ACL:
NO — D1, ADR-034 §12). Adds 10 ratified endpoints:

  GET  /assessments                        (assessment.view)
  POST /assessments                        (assessment.create)
  GET  /assessments/{id}                   (assessment.view  + ownership probe)
  POST /assessments/{id}/start             (assessment.update)
  POST /assessments/{id}/complete          (assessment.update)
  POST /assessments/{id}/publish           (assessment.result — results release)
  POST /assessments/{id}/reschedule        (assessment.update)
  POST /assessments/{id}/reopen            (assessment.update)
  POST /assessments/{id}/results           (assessment.grade)
  POST /assessments/{id}/notes             (assessment.update)

Patterns (attendance/BCMP-005/006 precedent):
  * every endpoint permission-gated (``assessment.view/create/update/
    grade/result`` — ADR-034 §6; NO ``assessment.delete`` — no delete
    command exists in the ratified surface, ADR-034 §6)
  * tenant-scoped repositories (ADR-028 §9 / ADR-027) + ownership probes:
    cross-tenant assessment access is 403 (ID-008A), never 404, never data
  * error mapping: NOT_FOUND->404 (assessment/program/level/group/student
    parity), INVALID_STATE->422 (level↔program parity), VALIDATION->400,
    CONFLICT->409 (lifecycle transitions + optimistic-lock/delete guards;
    ADR-034 §5.5 item 5 — lifecycle 409; BCMP-007A F-1)
  * lifecycle (ADR-034 §7 only): SCHEDULED -> IN_PROGRESS -> COMPLETED ->
    PUBLISHED (terminal) | IN_PROGRESS -> SCHEDULED (reschedule) |
    COMPLETED -> IN_PROGRESS (reopen)
  * ``school_id`` mirrors ``tenant_id`` in responses (zero translation,
    ADR-027); the ConcurrencyToken ``version`` is never exposed (ADR-028
    P4); ``started_by``/``completed_by``/``published_by``/``recorded_by``/
    ``created_by`` are the ambient ICurrentUser identity (capture-only)
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi import status as http_status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.assessment.commands import (
    AddAssessmentNoteCommand,
    CompleteAssessmentCommand,
    CreateAssessmentCommand,
    PublishAssessmentCommand,
    RecordResultCommand,
    ReopenAssessmentCommand,
    RescheduleAssessmentCommand,
    StartAssessmentCommand,
)
from app.application.assessment.dtos import (
    AssessmentDTO,
    AssessmentNoteDTO,
    AssessmentResultDTO,
)
from app.application.assessment.handlers import (
    AddAssessmentNoteHandler,
    CompleteAssessmentHandler,
    CreateAssessmentHandler,
    GetAssessmentByIdHandler,
    ListAssessmentsByGroupHandler,
    ListAssessmentsByStatusHandler,
    ListAssessmentsByStudentHandler,
    ListAssessmentsHandler,
    PublishAssessmentHandler,
    RecordResultHandler,
    ReopenAssessmentHandler,
    RescheduleAssessmentHandler,
    StartAssessmentHandler,
    _AssessmentReferenceValidator,
)
from app.application.assessment.queries import (
    GetAssessmentByIdQuery,
    ListAssessmentsByGroupQuery,
    ListAssessmentsByStatusQuery,
    ListAssessmentsByStudentQuery,
    ListAssessmentsQuery,
)
from app.db.session import get_db
from app.domains.assessment.identifiers import AssessmentId
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.assessment.assessment_repository import (
    SqlAlchemyAssessmentRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.group_repository import GroupRepository
from app.repositories.curriculum_repository import CurriculumRepository
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.assessment import (
    AssessmentCreate,
    AssessmentNoteCreate,
    AssessmentNoteResponse,
    AssessmentReschedule,
    AssessmentResponse,
    AssessmentResultRecord,
    AssessmentResultResponse,
)

router = APIRouter(tags=["Assessment"])


# ---------------------------------------------------------------------------
# Mapping + DI (application adapters — never in app/domains/)
# ---------------------------------------------------------------------------


def _to_result_response(
    dto: AssessmentResultDTO,
) -> AssessmentResultResponse:
    return AssessmentResultResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        assessment_id=dto.assessment_id,
        student_id=dto.student_id,
        overall_score=dto.overall_score,
        overall_grade=dto.overall_grade,
        pass_fail=dto.pass_fail,
        teacher_comments=dto.teacher_comments,
        recorded_by=dto.recorded_by,
        recorded_at=dto.recorded_at,
    )


def _to_note_response(dto: AssessmentNoteDTO) -> AssessmentNoteResponse:
    return AssessmentNoteResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        assessment_id=dto.assessment_id,
        content=dto.content,
        created_by=dto.created_by,
        created_at=dto.created_at,
    )


def _to_assessment_response(dto: AssessmentDTO) -> AssessmentResponse:
    """Schema boundary — ``school_id`` mirrors ``tenant_id`` (ADR-027 zero
    translation); status serializes the ``assessmentstatus`` name-token
    verbatim; no version exposed (ADR-028 P4). D2-C: ``subject_id`` is
    the Subject-only academic anchor."""
    return AssessmentResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        subject_id=dto.subject_id,
        program_id=dto.program_id,
        level_id=dto.level_id,
        status=dto.status.value,
        group_id=dto.group_id,
        scheduled_date=dto.scheduled_date,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
        results=[_to_result_response(r) for r in dto.results],
        notes=[_to_note_response(n) for n in dto.notes],
    )


def _assessment_repo(
    db: Session, tenant_id: str
) -> SqlAlchemyAssessmentRepository:
    return SqlAlchemyAssessmentRepository(db, tenant_id=tenant_id)


def _current_user_id(current_user: ICurrentUser) -> str | None:
    return current_user.user_id.value if current_user.user_id is not None else None


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (
        (error.message if error is not None else "Operation failed")
        or "Operation failed"
    )
    if code == "NOT_FOUND":
        return HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "INVALID_STATE":
        return HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail,
        )
    if code == "CONFLICT":
        return HTTPException(status_code=http_status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
        return HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail=detail)
    return HTTPException(
        status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail,
    )


def _run_command(handler, command) -> Any:
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=http_status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _run_query(handler, query):
    result = handler.handle(query)
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe_assessment_owned(
    db: Session, assessment_id: str, tenant_id: str
) -> None:
    """ID-008A ownership probe: cross-tenant access to an assessment is
    403, never 404, never data; a missing assessment stays 404 (parity).
    The probe reads UN-scoped (P3 — reads stay legal without a tenant
    scope) so it can tell "missing" (404) from "foreign" (403); write
    repos stay tenant-scoped (ADR-028 §9)."""
    assessment = SqlAlchemyAssessmentRepository(db).get_by_id(
        AssessmentId(assessment_id)
    )
    if assessment is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Assessment not found",
        )
    if assessment.tenant_id != tenant_id:
        raise ForbiddenHTTP("You do not have access to this assessment")


def _default_validator(db: Session) -> _AssessmentReferenceValidator:
    return _AssessmentReferenceValidator(
        ProgramRepository(db), LevelRepository(db),
        CurriculumRepository(db), GroupRepository(db), StudentRepository(db),
        SubjectRepository(db),
    )


# ---------------------------------------------------------------------------
# Endpoints (10; OpenAPI 66 -> 76)
# ---------------------------------------------------------------------------


@router.get(
    "/assessments", response_model=list[AssessmentResponse]
)
def list_assessments(
    status: str | None = None,
    group_id: str | None = None,
    student_id: str | None = None,
    current_user: ICurrentUser = Depends(require_permission("assessment.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """ADR-034 §7 ratified queries — the status/group/student filters are
    mutually exclusive (422 on combination); ListAssessmentsByType is NOT
    ratified (the type dimension is rejected — R-3)."""
    repo = _assessment_repo(db, tenant_id)
    filters = sum(
        x is not None for x in (status, group_id, student_id)
    )
    if filters > 1:
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="status, group_id and student_id filters are mutually "
            "exclusive",
        )
    if status is not None:
        dtos = _run_query(
            ListAssessmentsByStatusHandler(repo),
            ListAssessmentsByStatusQuery(
                tenant_id=tenant_id, status=status
            ),
        )
    elif group_id is not None:
        dtos = _run_query(
            ListAssessmentsByGroupHandler(repo),
            ListAssessmentsByGroupQuery(
                tenant_id=tenant_id, group_id=group_id
            ),
        )
    elif student_id is not None:
        dtos = _run_query(
            ListAssessmentsByStudentHandler(repo),
            ListAssessmentsByStudentQuery(
                tenant_id=tenant_id, student_id=student_id
            ),
        )
    else:
        dtos = _run_query(
            ListAssessmentsHandler(repo),
            ListAssessmentsQuery(tenant_id=tenant_id),
        )
    return [_to_assessment_response(d) for d in dtos]


@router.post(
    "/assessments",
    response_model=AssessmentResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def create_assessment(
    data: AssessmentCreate,
    current_user: ICurrentUser = Depends(require_permission("assessment.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _assessment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_assessment_response(
        _run_command(
            CreateAssessmentHandler(
                repo, uow, publisher, _default_validator(db)
            ),
            CreateAssessmentCommand(
                tenant_id=tenant_id,
                subject_id=data.subject_id,
                program_id=data.program_id,
                level_id=data.level_id,
                student_ids=tuple(data.student_ids),
                group_id=data.group_id,
                scheduled_date=data.scheduled_date,
            ),
        )
    )


@router.get(
    "/assessments/{assessment_id}",
    response_model=AssessmentResponse,
)
def get_assessment(
    assessment_id: str,
    current_user: ICurrentUser = Depends(require_permission("assessment.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_assessment_owned(db, assessment_id, tenant_id)
    dto = _run_query(
        GetAssessmentByIdHandler(_assessment_repo(db, tenant_id)),
        GetAssessmentByIdQuery(
            tenant_id=tenant_id, assessment_id=assessment_id
        ),
    )
    return _to_assessment_response(dto)


@router.post(
    "/assessments/{assessment_id}/start",
    response_model=AssessmentResponse,
)
def start_assessment(
    assessment_id: str,
    current_user: ICurrentUser = Depends(require_permission("assessment.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _assessment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_assessment_response(
        _run_command(
            StartAssessmentHandler(repo, uow, publisher),
            StartAssessmentCommand(
                tenant_id=tenant_id,
                assessment_id=assessment_id,
                started_by=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/assessments/{assessment_id}/complete",
    response_model=AssessmentResponse,
)
def complete_assessment(
    assessment_id: str,
    current_user: ICurrentUser = Depends(require_permission("assessment.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _assessment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_assessment_response(
        _run_command(
            CompleteAssessmentHandler(repo, uow, publisher),
            CompleteAssessmentCommand(
                tenant_id=tenant_id,
                assessment_id=assessment_id,
                completed_by=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/assessments/{assessment_id}/publish",
    response_model=AssessmentResponse,
)
def publish_assessment(
    assessment_id: str,
    current_user: ICurrentUser = Depends(require_permission("assessment.result")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """COMPLETED -> PUBLISHED — TERMINAL (ADR-034 §7): results released.
    Gated by ``assessment.result`` (results release — ADR-034 §6)."""
    repo = _assessment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_assessment_response(
        _run_command(
            PublishAssessmentHandler(repo, uow, publisher),
            PublishAssessmentCommand(
                tenant_id=tenant_id,
                assessment_id=assessment_id,
                published_by=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/assessments/{assessment_id}/reschedule",
    response_model=AssessmentResponse,
)
def reschedule_assessment(
    assessment_id: str,
    data: AssessmentReschedule,
    current_user: ICurrentUser = Depends(require_permission("assessment.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _assessment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_assessment_response(
        _run_command(
            RescheduleAssessmentHandler(repo, uow, publisher),
            RescheduleAssessmentCommand(
                tenant_id=tenant_id,
                assessment_id=assessment_id,
                scheduled_date=data.scheduled_date,
            ),
        )
    )


@router.post(
    "/assessments/{assessment_id}/reopen",
    response_model=AssessmentResponse,
)
def reopen_assessment(
    assessment_id: str,
    current_user: ICurrentUser = Depends(require_permission("assessment.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _assessment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_assessment_response(
        _run_command(
            ReopenAssessmentHandler(repo, uow, publisher),
            ReopenAssessmentCommand(
                tenant_id=tenant_id,
                assessment_id=assessment_id,
                started_by=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/assessments/{assessment_id}/results",
    response_model=AssessmentResultResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def record_assessment_result(
    assessment_id: str,
    data: AssessmentResultRecord,
    current_user: ICurrentUser = Depends(require_permission("assessment.grade")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _assessment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _to_result_response(
        _run_command(
            RecordResultHandler(repo, uow, publisher),
            RecordResultCommand(
                tenant_id=tenant_id,
                assessment_id=assessment_id,
                student_id=data.student_id,
                overall_score=data.overall_score,
                overall_grade=data.overall_grade,
                pass_fail=data.pass_fail,
                teacher_comments=data.teacher_comments,
                recorded_by=_current_user_id(current_user),
            ),
        )
    )


@router.post(
    "/assessments/{assessment_id}/notes",
    response_model=AssessmentNoteResponse,
    status_code=http_status.HTTP_201_CREATED,
)
def add_assessment_note(
    assessment_id: str,
    data: AssessmentNoteCreate,
    current_user: ICurrentUser = Depends(require_permission("assessment.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _assessment_repo(db, tenant_id)
    uow = SessionUnitOfWork(db)
    return _to_note_response(
        _run_command(
            AddAssessmentNoteHandler(repo, uow),
            AddAssessmentNoteCommand(
                tenant_id=tenant_id,
                assessment_id=assessment_id,
                content=data.content,
                created_by=_current_user_id(current_user),
            ),
        )
    )