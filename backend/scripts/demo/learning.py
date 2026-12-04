"""ACT-16 demo teaching and attendance (§3 — "lessons/learning sessions,
attendance").

Two shipped surfaces, kept apart because the codebase keeps them apart:

  * **Teaching BC — ``Lesson``** (``POST /lessons``, ADR-028 A1/BCMP-001).
    The taught record: lesson number, level/program code, teacher, topic,
    materials, and a status machine SCHEDULED -> IN_PROGRESS -> COMPLETED.
  * **Attendance BC — ``LearningSession`` + ``AttendanceRecord``**
    (``POST /sessions``, ``POST /attendance``, ADR-032). The register: a
    dated slot on a group, and one single-value record per enrollment.

Nothing links a ``Lesson`` row to a ``LearningSession`` row — no FK, no id
on either side. The seed does not invent one; it seeds both with the same
calendar slot so the demo reads coherently, which is the whole of the
relationship the shipped schema supports (ADR-032 §9 vocabulary freeze —
attendance invariants never reference ``lesson_id``).

**No scheduling machinery (§4).** Each lesson and each session is created by
an explicit call with an explicit datetime. There is no recurrence, no
term calendar, no holiday skip, and nothing cancels or postpones: those are
exactly the concepts §4 forbids, and the shipped cancel/postpone/reschedule
commands stay unused because using them here would put cancellation
machinery into the demo narrative.

**Where the data lands (REPAIR-02).** The four instants used to be calendar
literals — 2026-09-07 and 2026-09-09 — which put every row outside the two
windows the shipped screens actually ask for: the Dashboard keeps only
lessons whose date is *today*, and the Schedule asks ``/lessons`` for the
Saturday-first week containing today. A literal is correct for exactly one
week of the year and invisible for the other fifty-one. The instants are now
derived from the seed's execution date through the shipped
:class:`~app.domains.shared.clock.Clock` — see :func:`learning_window` for
the rule, which is four lines of arithmetic on one date and is *not* a
calendar: it names no term, no recurrence and no next occurrence.

**Attendance is a record, not a lifecycle (ADR-032 §5).** One value per
(enrollment, session). Nothing is corrected, locked, or amended afterwards.

**The four shipped invariants are exercised, not bypassed** — the register
only accepts an ACTIVE enrollment whose ``current_group_id`` matches the
session's group, which is precisely the state ``seed_enrollments`` left the
cohort in, and it refuses a duplicate (enrollment, session) pair.

**Idempotency (§7)** is probed per row on identity the tables already have:
``(group_id, lesson_number, calendar day)`` for a lesson — the day bound
applied by the shipped ``list_by_group`` filter, the same one the Schedule
screen's ``from``/``to`` query uses — ``(group_id, starts_at)`` for a
session, and ``get_by_enrollment_session`` — the repository probe the
shipped validator itself uses — for an attendance record. The lesson's
status machine doubles as its own guard: a COMPLETED lesson is re-read as
COMPLETED and neither begun nor completed again.

The day is part of that identity because the slot is now derived: a run
recognises the row it placed in *this* window and leaves every other row
alone. Nothing is deleted, nothing is re-dated, and a row an earlier run
placed in an earlier window keeps the date it was taught on — which is the
only honest thing to do with a lesson that has already been marked
COMPLETED (§10 — historical rows are not the seed's to rewrite).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from app.application.attendance.commands import (
    CreateLearningSessionCommand,
    RecordAttendanceCommand,
)
from app.application.attendance.handlers import (
    CreateLearningSessionHandler,
    RecordAttendanceHandler,
    _AttendanceRecordValidator,
    _LearningSessionReferenceValidator,
)
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.teaching.commands import (
    CompleteLessonCommand,
    CreateLessonCommand,
    StartLessonCommand,
)
from app.application.teaching.handlers import (
    CompleteLessonHandler,
    CreateLessonHandler,
    StartLessonHandler,
)
from app.domains.attendance.value_objects.attendance_status import (
    AttendanceStatus,
)
from app.domains.shared.clock import Clock, SystemClock
from app.domains.teaching.value_objects.lesson_status import LessonStatus
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.attendance.attendance_record_repository import (
    SqlAlchemyAttendanceRecordRepository,
)
from app.infrastructure.persistence.attendance.learning_session_repository import (
    SqlAlchemyLearningSessionRepository,
)
from app.infrastructure.persistence.teaching.lesson_repository import (
    SqlAlchemyLessonRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.group_repository import GroupRepository
from scripts.demo.academic import LEVEL_CODE, PROGRAM_CODE, PlacementPath
from scripts.demo.context import DemoContext, run
from scripts.demo.enrollment import EnrollmentSet
from scripts.demo.staff import (
    TEACHER_FIRST_NAME,
    TEACHER_LAST_NAME,
    StaffSet,
)

# Two lessons: one taught, one still ahead. Both explicit — see the module
# docstring on §4 and scheduling machinery.
LESSON_1_NUMBER = 1
LESSON_2_NUMBER = 2
LESSON_UNIT_NUMBER = 1

# Two hours of the day, and with the rule below the whole of the temporal
# policy. Both sit near the middle of the UTC day on purpose: ``lessons.date``
# is TIMESTAMPTZ and the Dashboard buckets the instant it reads back by the
# *browser's* calendar day, so a 09:00Z or 11:00Z slot is still "today" for
# every offset from UTC-11 to UTC+12, where a 00:30Z or a 23:00Z slot would
# not be. They differ from each other so that a Saturday run — the one day of
# the week on which the week's first day and today are the same date — still
# produces two distinguishable sessions under the ``(group_id, starts_at)``
# probe.
TAUGHT_HOUR = 9
UPCOMING_HOUR = 11

LESSON_1_TOPIC = "Greetings and classroom language"
LESSON_1_MATERIALS = "Starters Unit 1, pages 4-9 — flashcards, pair drills"

SESSION_DURATION_MINUTES = 90
SESSION_ROOM = "Room 2"
SESSION_LESSON = "Starters Unit 1 — greetings and classroom language"
SESSION_HOMEWORK = "Workbook pages 4-5"
SESSION_NOTES = "ACT-16 demo — first session of the placement group."

# Today's register: same group, same room, one slot later, and no attendance
# recorded against it. It is here because every other register in the demo is
# already fully filled, and a reception user who opens the attendance
# workspace in order to *take* attendance needs a session that has not been
# taken yet (§4 workflow C). One more row in a table the seed already writes —
# not a second kind of thing, and not a count being inflated.
OPEN_SESSION_LESSON = "Starters Unit 1 — numbers and classroom objects"
OPEN_SESSION_NOTES = (
    "REPAIR-02 demo — today's register, left open for attendance recording."
)

# Three of the four shipped statuses, applied by cohort position so a re-run
# lands the same value on the same enrollment. ABSENT is left unseeded: the
# demo has nothing to say with it that LATE and EXCUSED do not already show.
_ATTENDANCE_CYCLE: tuple[tuple[AttendanceStatus, str | None], ...] = (
    (AttendanceStatus.PRESENT, None),
    (AttendanceStatus.LATE, "Arrived 10 minutes late."),
    (AttendanceStatus.EXCUSED, "Family notified the office in advance."),
)


# ---------------------------------------------------------------------------
# Where the data lands — one date in, four instants out
# ---------------------------------------------------------------------------


def week_start_saturday(day: date) -> date:
    """The Saturday that opens ``day``'s week (Product Truth S-3).

    The same arithmetic the shipped ``Schedule.tsx`` already does before it
    asks the API for a week — ``sinceSaturday = (getDay() + 1) % 7`` —
    transcribed to Python, whose ``isoweekday`` counts from Monday where the
    browser's ``getDay`` counts from Sunday. Deriving it here rather than
    reading a boundary off the screen is the only way the seed and the screen
    can agree without the seed importing a calendar.
    """
    js_weekday = day.isoweekday() % 7  # Sun=0 … Sat=6, as the browser has it
    return day - timedelta(days=(js_weekday + 1) % 7)


@dataclass(frozen=True)
class LearningWindow:
    """The instants one run places its learning data on.

    Aware for the Teaching BC (``lessons.date``/``start_time``/``end_time``
    are TIMESTAMPTZ) and naive for the Attendance BC
    (``learning_sessions.starts_at`` is a bare TIMESTAMP) — the same
    asymmetry the two shipped schemas already have. The naive pair carries the
    same wall-clock hour as its aware counterpart, which is the convention the
    previous literals used and the reason the two surfaces read as one slot.
    """

    today: date
    week_start: date
    taught_at: datetime
    taught_ends_at: datetime
    upcoming_at: datetime
    taught_register_at: datetime
    open_register_at: datetime


def learning_window(clock: Clock | None = None) -> LearningWindow:
    """Derive this run's window from the execution date. The whole rule:

    * ``today`` is ``clock.today()`` — the shipped
      :class:`~app.domains.shared.clock.Clock`, whose ``SystemClock`` reads
      the UTC date. No demo clock is introduced; the one the application ships
      is used.
    * the taught lesson and its filled register land on
      ``week_start_saturday(today)`` at ``TAUGHT_HOUR``,
    * the upcoming lesson and the open register land on ``today`` at
      ``UPCOMING_HOUR``.

    That places one lesson on today (the Dashboard's window) and both lessons
    inside the Saturday-first week (the Schedule's window) on every possible
    execution date, and it is a pure function of one date: same date in, same
    instants out, which is what makes the seed re-runnable.
    """
    today = (clock or SystemClock()).today()
    week_start = week_start_saturday(today)
    taught_at = datetime.combine(week_start, time(TAUGHT_HOUR), tzinfo=UTC)
    upcoming_at = datetime.combine(today, time(UPCOMING_HOUR), tzinfo=UTC)
    return LearningWindow(
        today=today,
        week_start=week_start,
        taught_at=taught_at,
        taught_ends_at=taught_at + timedelta(minutes=SESSION_DURATION_MINUTES),
        upcoming_at=upcoming_at,
        taught_register_at=taught_at.replace(tzinfo=None),
        open_register_at=upcoming_at.replace(tzinfo=None),
    )


@dataclass(frozen=True)
class LearningSet:
    """What the teaching/attendance step produced.

    ``session_id`` still names the *filled* register. The field predates
    REPAIR-02 and its readers mean that row, so the open register arrives as a
    field beside it rather than as a change of meaning; ``session_ids`` is for
    the callers that want both.
    """

    lesson_ids: tuple[str, ...]
    session_id: str
    attendance_ids: tuple[str, ...]
    open_session_id: str

    @property
    def session_ids(self) -> tuple[str, ...]:
        """Both registers, in the order they were written."""
        return (self.session_id, self.open_session_id)


# ---------------------------------------------------------------------------
# Collaborators — the wirings app/api/v1/lessons.py and attendance.py use
# ---------------------------------------------------------------------------


def _lessons(ctx: DemoContext) -> SqlAlchemyLessonRepository:
    return SqlAlchemyLessonRepository(ctx.session, tenant_id=ctx.tenant_id)


def _sessions(ctx: DemoContext) -> SqlAlchemyLearningSessionRepository:
    return SqlAlchemyLearningSessionRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _records(ctx: DemoContext) -> SqlAlchemyAttendanceRecordRepository:
    return SqlAlchemyAttendanceRecordRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


# ---------------------------------------------------------------------------
# Teaching BC — the taught record
# ---------------------------------------------------------------------------


def find_lesson(
    ctx: DemoContext, group_id: str, lesson_number: int, *, on_day: date
) -> str | None:
    """``(group_id, lesson_number, on_day)`` — the seed recognising its row.

    A read over the tenant-scoped repository, not a uniqueness rule: the table
    does not constrain the triple and the seed does not ask it to (§7). The day
    bound is the shipped ``list_by_group`` filter — both ends inclusive,
    UTC-anchored, absent dates excluded — which is the predicate the Schedule
    screen's ``from``/``to`` query resolves to, so "the row I placed in this
    slot" and "the row that screen will show" are one question. A lesson an
    earlier run placed in an earlier window keeps its date and is simply not
    this run's row.
    """
    for lesson in _lessons(ctx).list_by_group(
        group_id, date_from=on_day, date_to=on_day
    ):
        if lesson.lesson_number == lesson_number:
            return str(lesson.id)
    return None


def create_lesson(
    ctx: DemoContext,
    *,
    group_id: str,
    lesson_number: int,
    level_code: str,
    program_code: str,
    teacher_id: str,
    teacher_name: str,
    when: datetime,
) -> str:
    """One SCHEDULED lesson. Returns the id, existing or new.

    ``unit_last_lesson_number``/``level_last_lesson_number`` stay ``None``:
    they arm the entity's milestone events, which is progression machinery
    the demo has no authorization to narrate (§4).
    """
    existing = find_lesson(ctx, group_id, lesson_number, on_day=when.date())
    if existing is not None:
        return existing
    dto = run(
        CreateLessonHandler(
            _lessons(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
        ),
        CreateLessonCommand(
            group_id=group_id,
            lesson_number=lesson_number,
            level_code=level_code,
            program_code=program_code,
            teacher_id=teacher_id,
            teacher_name=teacher_name,
            unit_number=LESSON_UNIT_NUMBER,
            date=when,
            start_time=when,
        ),
        f"Lesson {lesson_number} for group {group_id}",
    )
    return dto.id


def _lesson_status(ctx: DemoContext, lesson_id: str) -> str:
    lesson = _lessons(ctx).get_by_id(lesson_id)
    if lesson is None:
        raise KeyError(f"Lesson {lesson_id} is not in the demo tenant")
    return lesson.status


def teach_lesson(
    ctx: DemoContext,
    lesson_id: str,
    *,
    topic: str,
    materials: str,
    teacher_id: str,
    ends_at: datetime,
) -> None:
    """SCHEDULED -> IN_PROGRESS -> COMPLETED, one shipped command per edge.

    The status is re-read before each edge and the domain's own predicate
    decides, so the walk resumes from wherever a previous run stopped and a
    COMPLETED lesson is touched by nothing (§7, §8 — "the exact state
    transitions must use existing valid commands").
    """
    if LessonStatus.can_transition_to(
        _lesson_status(ctx, lesson_id), LessonStatus.IN_PROGRESS
    ):
        run(
            StartLessonHandler(
                _lessons(ctx),
                SessionUnitOfWork(ctx.session),
                InMemoryEventPublisher(),
            ),
            StartLessonCommand(lesson_id),
            f"Start of lesson {lesson_id}",
        )
    if LessonStatus.can_transition_to(
        _lesson_status(ctx, lesson_id), LessonStatus.COMPLETED
    ):
        run(
            CompleteLessonHandler(
                _lessons(ctx),
                SessionUnitOfWork(ctx.session),
                InMemoryEventPublisher(),
                tenant_id=ctx.tenant_id,
            ),
            CompleteLessonCommand(
                lesson_id,
                topic=topic,
                materials_covered=materials,
                end_time=ends_at,
                teacher_id=teacher_id,
            ),
            f"Completion of lesson {lesson_id}",
        )


# ---------------------------------------------------------------------------
# Attendance BC — the register
# ---------------------------------------------------------------------------


def find_session(
    ctx: DemoContext, group_id: str, starts_at: datetime
) -> str | None:
    """``(group_id, starts_at)`` — the seed recognising its own session row."""
    for session in _sessions(ctx).list_by_tenant(ctx.tenant_id):
        if session.group_id == group_id and session.starts_at == starts_at:
            return str(session.id)
    return None


def create_session(
    ctx: DemoContext,
    group_id: str,
    *,
    starts_at: datetime,
    duration_minutes: int,
    room: str | None = None,
    lesson: str | None = None,
    homework: str | None = None,
    notes: str | None = None,
) -> str:
    """One dated slot on the group. Returns the id, existing or new."""
    existing = find_session(ctx, group_id, starts_at)
    if existing is not None:
        return existing
    dto = run(
        CreateLearningSessionHandler(
            _sessions(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            DomainEventDispatcher(),
            _LearningSessionReferenceValidator(GroupRepository(ctx.session)),
        ),
        CreateLearningSessionCommand(
            tenant_id=ctx.tenant_id,
            group_id=group_id,
            starts_at=starts_at,
            duration_minutes=duration_minutes,
            room=room,
            lesson=lesson,
            homework=homework,
            notes=notes,
        ),
        f"Learning session for group {group_id} at {starts_at:%Y-%m-%d %H:%M}",
    )
    return dto.id


def record_attendance(
    ctx: DemoContext,
    *,
    enrollment_id: str,
    session_id: str,
    status: AttendanceStatus,
    notes: str | None = None,
) -> str:
    """One single-value record. Returns the id, existing or new.

    The probe is ``get_by_enrollment_session`` — the same repository read the
    shipped validator performs for its duplicate invariant, so idempotency
    here rests on the rule the surface already enforces (§7).
    """
    existing = _records(ctx).get_by_enrollment_session(
        ctx.tenant_id, enrollment_id, session_id
    )
    if existing is not None:
        return str(existing.id)
    dto = run(
        RecordAttendanceHandler(
            _records(ctx),
            SessionUnitOfWork(ctx.session),
            InMemoryEventPublisher(),
            DomainEventDispatcher(),
            _AttendanceRecordValidator(
                EnrollmentRepository(ctx.session),
                _sessions(ctx),
                _records(ctx),
            ),
        ),
        RecordAttendanceCommand(
            tenant_id=ctx.tenant_id,
            enrollment_id=enrollment_id,
            session_id=session_id,
            status=status,
            notes=notes,
            recorded_by=ctx.actor_id,
        ),
        f"{status.value} for enrollment {enrollment_id}",
    )
    return dto.id


# ---------------------------------------------------------------------------
# The step
# ---------------------------------------------------------------------------


def seed_learning(
    ctx: DemoContext,
    path: PlacementPath,
    staff: StaffSet,
    enrollments: EnrollmentSet,
    *,
    clock: Clock | None = None,
) -> LearningSet:
    """Two lessons and two registers, placed in this run's window.

    Order is the domain's: the lesson is taught and the register is filled only
    after ``seed_enrollments`` has left the cohort ACTIVE in this group,
    because that is what the attendance invariants require. The upcoming lesson
    is deliberately left SCHEDULED — a demo where every lesson is finished
    cannot show a teacher their next class, and it is also the row the
    Dashboard keeps, since it filters on ``status=SCHEDULED`` before it filters
    on today.

    ``clock`` is the seam the temporal tests use; unset it and the shipped
    ``SystemClock`` supplies the execution date (§3 — the existing clock, not a
    new one).
    """
    window = learning_window(clock)
    teacher_name = f"{TEACHER_FIRST_NAME} {TEACHER_LAST_NAME}"
    taught = create_lesson(
        ctx,
        group_id=path.group_id,
        lesson_number=LESSON_1_NUMBER,
        level_code=LEVEL_CODE,
        program_code=PROGRAM_CODE,
        teacher_id=staff.teacher_id,
        teacher_name=teacher_name,
        when=window.taught_at,
    )
    teach_lesson(
        ctx,
        taught,
        topic=LESSON_1_TOPIC,
        materials=LESSON_1_MATERIALS,
        teacher_id=staff.teacher_id,
        ends_at=window.taught_ends_at,
    )
    upcoming = create_lesson(
        ctx,
        group_id=path.group_id,
        lesson_number=LESSON_2_NUMBER,
        level_code=LEVEL_CODE,
        program_code=PROGRAM_CODE,
        teacher_id=staff.teacher_id,
        teacher_name=teacher_name,
        when=window.upcoming_at,
    )

    session_id = create_session(
        ctx,
        path.group_id,
        starts_at=window.taught_register_at,
        duration_minutes=SESSION_DURATION_MINUTES,
        room=SESSION_ROOM,
        lesson=SESSION_LESSON,
        homework=SESSION_HOMEWORK,
        notes=SESSION_NOTES,
    )
    open_session_id = create_session(
        ctx,
        path.group_id,
        starts_at=window.open_register_at,
        duration_minutes=SESSION_DURATION_MINUTES,
        room=SESSION_ROOM,
        lesson=OPEN_SESSION_LESSON,
        notes=OPEN_SESSION_NOTES,
    )

    # Only the taught register is filled. The open one is left empty on
    # purpose — see OPEN_SESSION_NOTES — and ABSENT stays unseeded on both
    # (§6: the ACT-16 omission is preserved, not revisited).
    attendance: list[str] = []
    for index, enrollment_id in enumerate(enrollments.all_ids):
        status, notes = _ATTENDANCE_CYCLE[index % len(_ATTENDANCE_CYCLE)]
        attendance.append(
            record_attendance(
                ctx,
                enrollment_id=enrollment_id,
                session_id=session_id,
                status=status,
                notes=notes,
            )
        )

    return LearningSet(
        lesson_ids=(taught, upcoming),
        session_id=session_id,
        attendance_ids=tuple(attendance),
        open_session_id=open_session_id,
    )
