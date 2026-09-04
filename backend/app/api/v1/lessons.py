"""Lessons API — Teaching bounded context (BCMP-001, greenfield).

First modernized BC per ADR-028 Amendment A1. Follows the ID-008A security
patterns:
  * every endpoint is permission-gated (``teaching.view/create/update``)
  * every repository is tenant-scoped (ADR-028 §9; ID-008A F4) — cross-tenant
    access yields 403 (ownership probe), never data
  * optimistic concurrency via ConcurrencyToken -> 409 on version clash
"""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.teaching.commands import (
    AddLessonNoteCommand,
    CancelLessonCommand,
    CompleteLessonCommand,
    CreateLessonCommand,
    PostponeLessonCommand,
    ReplaceTeacherCommand,
    RescheduleLessonCommand,
    StartLessonCommand,
)
from app.application.teaching.dtos import LessonDTO
from app.application.teaching.handlers import (
    AddLessonNoteHandler,
    CancelLessonHandler,
    CompleteLessonHandler,
    CreateLessonHandler,
    GetLessonByIdHandler,
    ListLessonsByGroupHandler,
    ListLessonsByStatusHandler,
    ListLessonsByTeacherHandler,
    ListLessonsHandler,
    PostponeLessonHandler,
    ReplaceTeacherHandler,
    RescheduleLessonHandler,
    StartLessonHandler,
)
from app.application.teaching.queries import (
    GetLessonByIdQuery,
    ListLessonsByGroupQuery,
    ListLessonsByStatusQuery,
    ListLessonsByTeacherQuery,
    ListLessonsQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.db.session import get_db
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.result import Failure, Result
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.teaching.lesson_repository import (
    SqlAlchemyLessonRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork

router = APIRouter(prefix="/lessons", tags=["Lessons"])


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class LessonCreate(BaseModel):
    group_id: str = Field(min_length=1, max_length=36)
    lesson_number: int = Field(ge=1)
    level_code: str = Field(max_length=20)
    program_code: str = Field(max_length=20)
    teacher_id: str = Field(max_length=36)
    teacher_name: str = Field(min_length=1, max_length=255)
    unit_number: int | None = Field(default=None, ge=1)
    date: datetime | None = None
    start_time: datetime | None = None
    unit_last_lesson_number: int | None = None
    level_last_lesson_number: int | None = None


class CompleteLessonRequest(BaseModel):
    topic: str = Field(max_length=255)
    materials_covered: str = Field(max_length=500)
    end_time: datetime | None = None
    teacher_id: str | None = Field(default=None, max_length=36)


class CancelLessonRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class PostponeLessonRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class RescheduleLessonRequest(BaseModel):
    date: datetime
    start_time: datetime


class ReplaceTeacherRequest(BaseModel):
    substitute_teacher_id: str = Field(min_length=1, max_length=36)
    substitute_teacher_name: str = Field(min_length=1, max_length=255)


class AddLessonNoteRequest(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


# ---------------------------------------------------------------------------
# DI + adapters (ADR-028: application adapter — never in app/domains/)
# ---------------------------------------------------------------------------

def _repo(db: Session, tenant_id: str) -> SqlAlchemyLessonRepository:
    return SqlAlchemyLessonRepository(db, tenant_id=tenant_id)


def _probe_owned(
    db: Session, lesson_id: str, tenant_id: str
) -> None:
    """ID-008A F4 pattern: cross-tenant access is 403, not 404.

    Scoped lookup first; if the lesson exists in another tenant, the probe
    repository (tenant-agnostic, probe-only) disambiguates 403 vs 404. No
    data is returned from the unscoped path.
    """
    if _repo(db, tenant_id).exists_by_id(lesson_id):
        return
    probe = SqlAlchemyLessonRepository(db)
    if probe.exists_by_id(lesson_id):
        raise ForbiddenHTTP("You do not have access to this lesson")
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")


def _fail(result: Result[object, Failure]) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (error.message if error is not None else "Operation failed") or "Operation failed"
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "INVALID_STATE":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


def _run_command(handler, command) -> LessonDTO:
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _run_query(handler, query):
    result = handler.handle(query)
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("", response_model=list[LessonDTO])
def list_lessons(
    status_filter: str | None = Query(default=None, alias="status"),
    group_id: str | None = None,
    teacher_id: str | None = None,
    date_from: date | None = Query(
        default=None,
        alias="from",
        description=(
            "ACT-09: optional calendar-date lower bound (YYYY-MM-DD), "
            "INCLUSIVE - a lesson on this day is returned."
        ),
    ),
    date_to: date | None = Query(
        default=None,
        alias="to",
        description=(
            "ACT-09: optional calendar-date upper bound (YYYY-MM-DD), "
            "INCLUSIVE - a lesson at any time on this day is returned."
        ),
    ),
    current_user=Depends(require_permission("teaching.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100, description="Pilot pagination: max rows (ADR-043)"),
    offset: int = Query(default=0, ge=0, description="Pilot pagination: row offset (ADR-043)"),
):
    """List lessons for the authenticated tenant.

    ``from``/``to`` are optional calendar-date bounds, INCLUSIVE at both ends,
    applied in SQL (ACT-09 / S-6). Omitting both preserves the previous
    unfiltered contract exactly; a lesson with no date is never inside a
    bounded range. The bounds narrow the result - they never widen tenant
    scope, which stays enforced by the repository (ID-008A F4).
    """
    repo = _repo(db, tenant_id)
    if status_filter is not None:
        dtos = _run_query(
            ListLessonsByStatusHandler(repo),
            ListLessonsByStatusQuery(status_filter, date_from, date_to),
        )
    elif group_id is not None:
        dtos = _run_query(
            ListLessonsByGroupHandler(repo),
            ListLessonsByGroupQuery(group_id, date_from, date_to),
        )
    elif teacher_id is not None:
        dtos = _run_query(
            ListLessonsByTeacherHandler(repo),
            ListLessonsByTeacherQuery(teacher_id, date_from, date_to),
        )
    else:
        dtos = _run_query(
            ListLessonsHandler(repo), ListLessonsQuery(date_from, date_to)
        )
    return dtos[offset : offset + limit]


@router.post("", response_model=LessonDTO, status_code=status.HTTP_201_CREATED)
def create_lesson(
    data: LessonCreate,
    current_user=Depends(require_permission("teaching.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    handler = CreateLessonHandler(repo, uow, publisher)
    command = CreateLessonCommand(
        group_id=data.group_id,
        lesson_number=data.lesson_number,
        level_code=data.level_code,
        program_code=data.program_code,
        teacher_id=data.teacher_id,
        teacher_name=data.teacher_name,
        unit_number=data.unit_number,
        date=data.date,
        start_time=data.start_time,
        unit_last_lesson_number=data.unit_last_lesson_number,
        level_last_lesson_number=data.level_last_lesson_number,
    )
    return _run_command(handler, command)


@router.get("/{lesson_id}", response_model=LessonDTO)
def get_lesson(
    lesson_id: str,
    current_user=Depends(require_permission("teaching.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, lesson_id, tenant_id)
    result = _run_query(
        GetLessonByIdHandler(_repo(db, tenant_id)),
        GetLessonByIdQuery(lesson_id),
    )
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")
    return result


@router.post("/{lesson_id}/start", response_model=LessonDTO)
def start_lesson(
    lesson_id: str,
    current_user=Depends(require_permission("teaching.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, lesson_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(StartLessonHandler(repo, uow, publisher), StartLessonCommand(lesson_id))


@router.post("/{lesson_id}/complete", response_model=LessonDTO)
def complete_lesson(
    lesson_id: str,
    data: CompleteLessonRequest,
    current_user=Depends(require_permission("teaching.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, lesson_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        CompleteLessonHandler(repo, uow, publisher, tenant_id=tenant_id),
        CompleteLessonCommand(
            lesson_id,
            topic=data.topic,
            materials_covered=data.materials_covered,
            end_time=data.end_time,
            teacher_id=data.teacher_id or "",
        ),
    )


@router.post("/{lesson_id}/cancel", response_model=LessonDTO)
def cancel_lesson(
    lesson_id: str,
    data: CancelLessonRequest,
    current_user=Depends(require_permission("teaching.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, lesson_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        CancelLessonHandler(repo, uow, publisher),
        CancelLessonCommand(lesson_id, data.reason),
    )


@router.post("/{lesson_id}/postpone", response_model=LessonDTO)
def postpone_lesson(
    lesson_id: str,
    data: PostponeLessonRequest,
    current_user=Depends(require_permission("teaching.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, lesson_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        PostponeLessonHandler(repo, uow, publisher),
        PostponeLessonCommand(lesson_id, data.reason),
    )


@router.post("/{lesson_id}/reschedule", response_model=LessonDTO)
def reschedule_lesson(
    lesson_id: str,
    data: RescheduleLessonRequest,
    current_user=Depends(require_permission("teaching.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, lesson_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        RescheduleLessonHandler(repo, uow, publisher),
        RescheduleLessonCommand(lesson_id, data.date, data.start_time),
    )


@router.put("/{lesson_id}/teacher", response_model=LessonDTO)
def replace_teacher(
    lesson_id: str,
    data: ReplaceTeacherRequest,
    current_user=Depends(require_permission("teaching.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, lesson_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        ReplaceTeacherHandler(repo, uow, publisher),
        ReplaceTeacherCommand(lesson_id, data.substitute_teacher_id, data.substitute_teacher_name),
    )


@router.post("/{lesson_id}/note", response_model=LessonDTO)
def add_lesson_note(
    lesson_id: str,
    data: AddLessonNoteRequest,
    current_user=Depends(require_permission("teaching.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_owned(db, lesson_id, tenant_id)
    repo = _repo(db, tenant_id)
    uow: UnitOfWork = SessionUnitOfWork(db)
    publisher = InMemoryEventPublisher()
    return _run_command(
        AddLessonNoteHandler(repo, uow, publisher),
        AddLessonNoteCommand(lesson_id, data.note),
    )
