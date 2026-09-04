"""REPAIR-02 §12 — the facts the temporal repair has to prove.

The act names six. This module is one test per fact, in its order:

=====  ==========================================  ===============================
§12 A  today holds learning data                   ``test_today_holds_…``
§12 B  the Saturday-first week holds more          ``test_the_current_week_…``
§12 C  a repeated run converges on the window      ``test_a_repeated_run_…``
§12 C  a later run leaves the earlier window       ``test_a_later_run_leaves_…``
§12 D  only the demo tenant is written             ``test_only_the_demo_tenant_…``
§12 E  the rows hang off the seeded relationships  ``test_the_learning_rows_…``
§12 F  no new scheduling or attendance semantics   ``test_no_new_scheduling_…``
=====  ==========================================  ===============================

The first fact is answered twice, once without a database at all. §3's date
rule is a pure function of one date, so ``test_the_window_rule_…`` sweeps it
over a year of execution dates: a property that holds on every possible seed
day is worth more than one observed to hold on the day the suite last ran.

**The clock is pinned, not read.** Every database test injects a fixed
``Clock``, so the assertions name exact instants instead of recomputing the
rule they are meant to be checking — a test that derived its expectations from
``learning_window`` would agree with a wrong rule as readily as a right one.

**The screens' own predicate does the reading.** Where the fact is "the
Schedule will show this", the query is the shipped repository call the API
makes — ``list_all(date_from=…, date_to=…)`` — and not a hand-written SQL
window that could be inclusive where the shipped one is half-open.

**One test, one seed run** (as in ``test_seed_demo_data``): each starts from an
empty migrated schema and seeds what it needs.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domains.attendance.value_objects.attendance_status import (
    AttendanceStatus,
)
from app.domains.shared.clock import Clock
from app.domains.teaching.value_objects.lesson_status import LessonStatus
from app.infrastructure.persistence.teaching.lesson_repository import (
    SqlAlchemyLessonRepository,
)
from scripts.demo.learning import (
    LESSON_1_NUMBER,
    LESSON_2_NUMBER,
    TAUGHT_HOUR,
    UPCOMING_HOUR,
    learning_window,
    week_start_saturday,
)
from scripts.demo.runner import seed_all
from tests.scripts.demo.conftest import (
    DemoBed,
    rows_in,
    tenant_fingerprints,
)

# The act's own verification date — "Today during verification is 2026-09-03" —
# so the numbers in these assertions are the numbers the act quotes.
VERIFICATION_DAY = date(2026, 9, 3)
STATED_WEEK = (date(2026, 8, 29), date(2026, 9, 4))

LEARNING_TABLES = ("lessons", "learning_sessions", "attendance_records")


class PinnedClock(Clock):
    """A fixed execution date — the seam ``seed_learning`` already accepts.

    The full shipped ``Clock`` contract is implemented rather than a subset:
    the seed asks only for ``today()``, but a double that satisfied only the
    method its collaborator happens to call today would stop being a ``Clock``
    the moment that changed.
    """

    def __init__(self, day: date) -> None:
        self._day = day

    def now(self) -> datetime:
        return datetime.combine(self._day, time(hour=12), tzinfo=UTC)

    def today(self) -> date:
        return self._day

    def utc_now(self) -> datetime:
        return self.now()


def lessons_between(bed: DemoBed, first: date, last: date) -> list:
    """The rows ``GET /api/v1/lessons?from=&to=`` resolves to, for this tenant."""
    repo = SqlAlchemyLessonRepository(bed.session, tenant_id=bed.tenant_id)
    return repo.list_all(date_from=first, date_to=last)


def learning_counts(session: Session, tenant_id: str) -> dict[str, int]:
    return {t: rows_in(session, t, tenant_id) for t in LEARNING_TABLES}


def rows_for_session(session: Session, session_id: str) -> list[str]:
    """The attendance statuses recorded against one register."""
    return list(
        session.execute(
            text(
                "SELECT status FROM attendance_records WHERE session_id = :session"
            ),
            {"session": session_id},
        ).scalars()
    )

# ---------------------------------------------------------------------------
# §3 — the rule, before any database is involved
# ---------------------------------------------------------------------------


def test_the_window_rule_holds_on_every_execution_date() -> None:
    """§3/§12 A+B+C — the four properties the two screens need, swept.

    A year of consecutive execution dates, and on each one: the upcoming
    lesson is on the execution date (the Dashboard's window), both lessons are
    inside the Saturday-first week that contains it (the Schedule's window),
    that week opens on a Saturday no more than six days back, and the two
    registers are distinguishable — which is not free, because on a Saturday
    run the week's first day *is* today.

    Determinism is asserted as identity, not as similarity: the same date in
    must give the same object out, or "re-runnable" would rest on nothing.
    """
    for offset in range(400):
        day = date(2026, 1, 1) + timedelta(days=offset)
        w = learning_window(PinnedClock(day))
        week_end = w.week_start + timedelta(days=6)

        assert w.upcoming_at.date() == day, f"{day}: upcoming lesson is not today"
        assert w.week_start.isoweekday() == 6, f"{day}: {w.week_start} is not a Saturday"
        assert 0 <= (day - w.week_start).days <= 6, f"{day}: week does not contain today"
        for label, when in (("taught", w.taught_at), ("upcoming", w.upcoming_at)):
            assert w.week_start <= when.date() <= week_end, (
                f"{day}: the {label} lesson at {when} is outside {w.week_start}..{week_end}"
            )
        assert w.taught_register_at != w.open_register_at, f"{day}: one register, not two"
        assert w.taught_ends_at > w.taught_at, f"{day}: the taught lesson ends before it starts"

        assert learning_window(PinnedClock(day)) == w, f"{day}: not deterministic"

def test_the_rule_produces_the_week_the_act_names() -> None:
    """§3 — the derivation reproduces the boundaries the act states as fact.

    The act's own diagnosis fixes both ends: "Today during verification is
    2026-09-03" and the Schedule asks for "2026-08-29 → 2026-09-04". Sweeping
    properties cannot catch a rule that is off by a day in a way that is
    self-consistent; these four literals can.
    """
    w = learning_window(PinnedClock(VERIFICATION_DAY))

    assert (w.week_start, w.week_start + timedelta(days=6)) == STATED_WEEK
    assert w.taught_at == datetime(2026, 8, 29, TAUGHT_HOUR, tzinfo=UTC)
    assert w.upcoming_at == datetime(2026, 9, 3, UPCOMING_HOUR, tzinfo=UTC)
    assert w.taught_register_at == datetime(2026, 8, 29, TAUGHT_HOUR)  # noqa: DTZ001
    assert w.open_register_at == datetime(2026, 9, 3, UPCOMING_HOUR)  # noqa: DTZ001

    # The naive/aware split is the two schemas', not a preference: a register
    # instant handed to a TIMESTAMPTZ column, or the reverse, is the bug the
    # ``DTZ001`` suppressions in the seed exist to keep visible.
    assert w.taught_at.tzinfo is not None and w.upcoming_at.tzinfo is not None
    assert w.taught_register_at.tzinfo is None and w.open_register_at.tzinfo is None

    # And the old literals are gone from the window entirely.
    assert w.taught_at.date() != date(2026, 9, 7)
    assert w.upcoming_at.date() != date(2026, 9, 9)


def test_the_week_helper_agrees_with_the_schedule_screens_arithmetic() -> None:
    """S-3 — the Saturday-first week, checked against a written-out table.

    ``week_start_saturday`` computes ``(getDay() + 1) % 7`` the way
    ``Schedule.tsx`` does. Re-deriving that expression here would only prove
    the seed can copy itself, so the expectation is a hand-written map from
    Python's Monday-based ``weekday()`` to the number of days back to that
    week's Saturday. Two different shapes of the same convention: an
    off-by-one in either one fails.
    """
    back_to_saturday = {0: 2, 1: 3, 2: 4, 3: 5, 4: 6, 5: 0, 6: 1}
    for offset in range(400):
        day = date(2026, 1, 1) + timedelta(days=offset)
        expected = day - timedelta(days=back_to_saturday[day.weekday()])
        assert week_start_saturday(day) == expected, day
        assert week_start_saturday(day).isoweekday() == 6, day

# ---------------------------------------------------------------------------
# §12 A — today
# ---------------------------------------------------------------------------


def test_today_holds_a_scheduled_lesson_and_an_open_register(bed: DemoBed) -> None:
    """§12 A — "at least one lesson/session in the Dashboard's today window".

    The Dashboard asks for ``status=SCHEDULED`` and then keeps the rows whose
    date is today, so both halves are asserted: the row exists on today's date
    *and* it is SCHEDULED. A COMPLETED lesson on today would satisfy a
    date-only check and still leave the screen empty.

    The read goes through the shipped repository with ``from``/``to`` both set
    to today — the predicate ``GET /api/v1/lessons`` resolves to — so what is
    proved is that the API returns it, not that a row is somewhere in a table.
    """
    result = seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY))

    today = lessons_between(bed, VERIFICATION_DAY, VERIFICATION_DAY)
    assert len(today) == 1, f"{len(today)} lessons on {VERIFICATION_DAY}, expected 1"
    lesson = today[0]
    assert lesson.status == LessonStatus.SCHEDULED
    assert lesson.lesson_number == LESSON_2_NUMBER
    assert lesson.date == datetime(2026, 9, 3, UPCOMING_HOUR, tzinfo=UTC)
    assert str(lesson.id) == result.learning.lesson_ids[1]
    assert lesson.group_id == result.path.group_id

    # And the register the attendance workspace opens for today. It carries the
    # free-text ``lesson`` label ADR-032 §9 froze, and no attendance yet.
    registers = bed.session.execute(
        text(
            "SELECT id, lesson, room FROM learning_sessions "
            "WHERE tenant_id = :tenant AND starts_at >= :day AND starts_at < :next"
        ),
        {
            "tenant": bed.tenant_id,
            "day": datetime.combine(VERIFICATION_DAY, time.min),
            "next": datetime.combine(
                VERIFICATION_DAY + timedelta(days=1), time.min
            ),
        },
    ).all()
    assert len(registers) == 1, f"{len(registers)} registers today, expected 1"
    assert str(registers[0].id) == result.learning.open_session_id
    assert registers[0].lesson, "the register carries no free-text lesson label"
    assert not rows_for_session(bed.session, result.learning.open_session_id)

# ---------------------------------------------------------------------------
# §12 B — the current Saturday-first week
# ---------------------------------------------------------------------------


def test_the_current_week_holds_both_lessons_and_both_registers(bed: DemoBed) -> None:
    """§12 B — "additional data within the current Saturday-first week".

    Three statements. The week the Schedule asks for holds both lessons, one
    taught and one ahead, which is the state that makes the screen readable
    rather than merely non-empty. Both registers fall in the same week. And the
    weeks on either side hold nothing — without that, a seed that scattered
    rows across the calendar would pass a containment check.
    """
    result = seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY))
    first, last = STATED_WEEK

    week = lessons_between(bed, first, last)
    assert {str(lesson.id) for lesson in week} == set(result.learning.lesson_ids)
    assert sorted(lesson.lesson_number for lesson in week) == [
        LESSON_1_NUMBER,
        LESSON_2_NUMBER,
    ]
    by_number = {lesson.lesson_number: lesson for lesson in week}
    assert by_number[LESSON_1_NUMBER].status == LessonStatus.COMPLETED
    assert by_number[LESSON_2_NUMBER].status == LessonStatus.SCHEDULED
    assert by_number[LESSON_1_NUMBER].date == datetime(
        2026, 8, 29, TAUGHT_HOUR, tzinfo=UTC
    )

    registers = bed.session.execute(
        text(
            "SELECT starts_at FROM learning_sessions WHERE tenant_id = :tenant "
            "ORDER BY starts_at"
        ),
        {"tenant": bed.tenant_id},
    ).scalars()
    days = [value.date() for value in registers]
    assert days == [first, VERIFICATION_DAY], f"registers landed on {days}"

    assert not lessons_between(bed, first - timedelta(days=7), first - timedelta(days=1))
    assert not lessons_between(bed, last + timedelta(days=1), last + timedelta(days=7))

def test_one_register_is_filled_and_one_is_left_to_take(bed: DemoBed) -> None:
    """§4 C/§6 — the attendance workflow has both of the states it needs.

    The taught session carries the cohort's register, so Student 360's
    attendance tab and the group's history have something to show. Today's
    session carries none, so a reception user can actually *take* attendance —
    a demo in which every register is already complete cannot exercise the
    workflow it ships.

    ABSENT stays unseeded on both. That is the ACT-16 omission §6 tells this
    act to preserve, so it is asserted rather than assumed: an act that quietly
    added a fourth status would be making an attendance decision it has no
    authorization to make.
    """
    result = seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY))

    filled = rows_for_session(bed.session, result.learning.session_id)
    assert sorted(filled) == sorted(
        (
            AttendanceStatus.PRESENT.value,
            AttendanceStatus.LATE.value,
            AttendanceStatus.EXCUSED.value,
        )
    )
    assert len(filled) == len(result.enrollments.all_ids)
    assert rows_for_session(bed.session, result.learning.open_session_id) == []

    every_status = bed.session.execute(
        text("SELECT DISTINCT status FROM attendance_records WHERE tenant_id = :tenant"),
        {"tenant": bed.tenant_id},
    ).scalars()
    assert AttendanceStatus.ABSENT.value not in set(every_status)

# ---------------------------------------------------------------------------
# §12 C — determinism and convergence
# ---------------------------------------------------------------------------


def test_a_repeated_run_converges_on_the_same_window(bed: DemoBed) -> None:
    """§11/§12 C — "the second run must converge to the same intended dataset".

    Two runs on the same execution date. Same ids back, no learning table
    gains a row, and — the statement that catches the subtle failure — no row's
    content moves, so nothing was "found" and then rewritten with a fresh
    ``updated_at`` and a bumped version.

    The last assertion is this act's own risk: the slot is part of what the
    seed recognises now, so a probe that read the day differently on the second
    pass would leave two lessons carrying the same number in the same group.
    """
    first = seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY))
    before = tenant_fingerprints(bed.session, bed.tenant_id)

    second = seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY))
    after = tenant_fingerprints(bed.session, bed.tenant_id)

    assert second.learning == first.learning
    for table in LEARNING_TABLES:
        assert before[table].count == after[table].count, f"{table} grew on the re-run"
        assert before[table].digest == after[table].digest, f"{table} was rewritten"

    numbered = bed.session.execute(
        text(
            "SELECT lesson_number, count(*) FROM lessons WHERE tenant_id = :tenant "
            "GROUP BY lesson_number ORDER BY lesson_number"
        ),
        {"tenant": bed.tenant_id},
    ).all()
    assert [tuple(row) for row in numbered] == [(LESSON_1_NUMBER, 1), (LESSON_2_NUMBER, 1)]

def test_a_later_run_leaves_the_earlier_window_untouched(bed: DemoBed) -> None:
    """§10/§11 — a run in a new week adds that week; it re-dates nothing.

    This is the property that decides what the repair may do to a tenant that
    was already seeded. The seed recognises the row it placed in *this* window,
    so a run a week later does not recognise last week's row — and the right
    outcome is to leave it exactly as it is. Moving it would mean re-dating a
    lesson already marked COMPLETED and a register already signed, which is
    what §10 means by not rewriting historical rows, and would need a shipped
    reschedule command §5 puts out of reach anyway.

    So both windows coexist: last week keeps its dates and statuses, this week
    gets its own pair of lessons and pair of registers, and nothing is deleted.
    The cost is honest and bounded — a seed run on a new day adds a day's worth
    of demo data rather than replacing yesterday's.
    """
    first = seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY))
    kept = {
        str(lesson.id): (lesson.date, lesson.status)
        for lesson in lessons_between(bed, *STATED_WEEK)
    }
    assert len(kept) == 2

    second = seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY + timedelta(days=7)))

    assert {
        str(lesson.id): (lesson.date, lesson.status)
        for lesson in lessons_between(bed, *STATED_WEEK)
    } == kept

    later = lessons_between(
        bed, STATED_WEEK[0] + timedelta(days=7), STATED_WEEK[1] + timedelta(days=7)
    )
    assert {str(lesson.id) for lesson in later} == set(second.learning.lesson_ids)
    assert set(second.learning.lesson_ids).isdisjoint(first.learning.lesson_ids)
    assert set(second.learning.session_ids).isdisjoint(first.learning.session_ids)

    assert learning_counts(bed.session, bed.tenant_id) == {
        "lessons": 4,
        "learning_sessions": 4,
        "attendance_records": 6,
    }

# ---------------------------------------------------------------------------
# §12 D — tenant isolation
# ---------------------------------------------------------------------------


def test_only_the_demo_tenant_receives_learning_rows(bed: DemoBed) -> None:
    """§12 D/§13 — the repair writes to the proven demo tenant and nowhere else.

    The bed's second school is the existing isolation fixture, kept rather than
    replaced (§12 D). Its fingerprints are taken across every tenanted table
    before the run and must be identical after it, and the three tables this
    repair writes must hold nothing of its.

    The complement is checked too: every row in the three learning tables
    belongs to the demo tenant. A row written with an empty or wrong
    ``tenant_id`` would sit in neither tenant's fingerprint and both of the
    checks above would miss it.
    """
    before = tenant_fingerprints(bed.session, bed.other_tenant_id)

    seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY))

    after = tenant_fingerprints(bed.session, bed.other_tenant_id)
    moved = sorted(table for table, old in before.items() if old != after[table])
    assert not moved, f"the seed moved another tenant's rows in: {moved}"
    assert learning_counts(bed.session, bed.other_tenant_id) == {
        "lessons": 0,
        "learning_sessions": 0,
        "attendance_records": 0,
    }

    # The other school's own rows are still its own, unmoved by the run.
    for table, ids in bed.other_rows.items():
        found = bed.session.execute(
            text(f"SELECT count(*) FROM {table} WHERE id = ANY(:ids)"),
            {"ids": list(ids)},
        ).scalar_one()
        assert found == len(ids), f"{table}: the fixture's rows are gone"

    for table in LEARNING_TABLES:
        strays = bed.session.execute(
            text(f"SELECT count(*) FROM {table} WHERE tenant_id <> :tenant"),
            {"tenant": bed.tenant_id},
        ).scalar_one()
        assert strays == 0, f"{table}: {strays} rows outside the demo tenant"

# ---------------------------------------------------------------------------
# §12 E — the relationships the screens navigate
# ---------------------------------------------------------------------------


def test_the_learning_rows_hang_off_the_seeded_relationships(bed: DemoBed) -> None:
    """§5/§12 E — the whole chain, read as joins rather than as ids.

    §5 draws it: student → enrollment → group → teacher assignment → lesson /
    learning session → attendance. Each link is asserted against the id the
    pipeline handed back for the *other* end, so a row pointing at a plausible
    but different group or teacher fails.

    The teacher assignment is also asserted to cover the execution date. That is
    what workflow F needs — a teacher whose assignment had lapsed would have no
    group to open — and it is a read, not a rule: nothing here decides when an
    assignment is effective, it only checks that the demo's one is.
    """
    result = seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY))
    group_id = result.path.group_id

    for lesson in lessons_between(bed, *STATED_WEEK):
        assert lesson.group_id == group_id
        assert lesson.teacher_id == result.staff.teacher_id
        assert lesson.teacher_name, "a lesson with no teacher name reads as unassigned"

    registers = bed.session.execute(
        text("SELECT id, group_id FROM learning_sessions WHERE tenant_id = :tenant"),
        {"tenant": bed.tenant_id},
    ).all()
    assert {row.group_id for row in registers} == {group_id}
    assert {str(row.id) for row in registers} == set(result.learning.session_ids)

    chain = bed.session.execute(
        text(
            "SELECT a.id, e.student_id, e.current_group_id, e.status "
            "FROM attendance_records a JOIN enrollments e ON e.id = a.enrollment_id "
            "WHERE a.tenant_id = :tenant AND a.session_id = :register"
        ),
        {"tenant": bed.tenant_id, "register": result.learning.session_id},
    ).all()
    assert {str(row.id) for row in chain} == set(result.learning.attendance_ids)
    assert {row.current_group_id for row in chain} == {group_id}
    assert set(result.people.student_ids) >= {row.student_id for row in chain}

    assignment = bed.session.execute(
        text(
            "SELECT group_id, teacher_id, effective_from, effective_to "
            "FROM group_teacher_assignment WHERE tenant_id = :tenant"
        ),
        {"tenant": bed.tenant_id},
    ).one()
    assert assignment.group_id == group_id
    assert assignment.teacher_id == result.staff.teacher_id
    assert assignment.effective_from <= VERIFICATION_DAY
    assert assignment.effective_to is None or assignment.effective_to >= VERIFICATION_DAY

# ---------------------------------------------------------------------------
# §12 F / §5 / §7 — nothing new was added on the way past
# ---------------------------------------------------------------------------


def test_no_scheduling_or_attendance_capability_was_added(bed: DemoBed) -> None:
    """§5/§7/§12 F — the surfaces this repair had the opportunity to grow.

    Placing rows in a date window is exactly the change that tempts a
    scheduling model into existence, so the four things §5 forbids are read
    back off the database:

    * every lesson rests in SCHEDULED or COMPLETED — no lesson was cancelled,
      postponed or rescheduled, and the shipped commands that would do it stay
      unused, which is also visible in the two reason columns being empty;
    * ``learning_sessions`` still has no column referencing a lesson, so the FK
      ADR-032 §9 froze was not quietly introduced;
    * no register was given a recurrence, room-booking or capacity companion —
      the table's own column list is the whole of what was written;
    * the group holds no capacity or waitlist state: occupancy is still ACTIVE
      enrollments with ``current_group_id``, counted by nobody (OD-G7).
    """
    result = seed_all(bed.session, clock=PinnedClock(VERIFICATION_DAY))

    resting = bed.session.execute(
        text(
            "SELECT status, count(*) FROM lessons WHERE tenant_id = :tenant "
            "GROUP BY status ORDER BY status"
        ),
        {"tenant": bed.tenant_id},
    ).all()
    assert [tuple(row) for row in resting] == [
        (LessonStatus.COMPLETED, 1),
        (LessonStatus.SCHEDULED, 1),
    ]

    reasons = bed.session.execute(
        text(
            "SELECT count(*) FROM lessons WHERE tenant_id = :tenant AND ("
            "cancellation_reason IS NOT NULL OR postponement_reason IS NOT NULL "
            "OR substitute_teacher_id IS NOT NULL)"
        ),
        {"tenant": bed.tenant_id},
    ).scalar_one()
    assert reasons == 0, "a cancellation, postponement or substitution was demoed"
    columns = set(
        bed.session.execute(
            text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name = 'learning_sessions'"
            )
        ).scalars()
    )
    assert "lesson_id" not in columns, "ADR-032 §9: attendance never references a lesson"
    assert not {
        "recurrence",
        "recurrence_rule",
        "repeats",
        "capacity",
        "max_students",
        "cancelled_at",
        "rescheduled_from",
    } & columns, f"a scheduling column appeared in learning_sessions: {sorted(columns)}"

    group = bed.session.execute(
        text("SELECT * FROM groups WHERE id = :group"),
        {"group": result.path.group_id},
    ).mappings().one()
    assert not {"waitlist_count", "reserved_seats", "is_full", "seats_taken"} & set(group)

    # Occupancy is still the definition OD-G7 gives it, and nothing enforced it:
    # three ACTIVE enrollments point at the group, and the seed asked no one
    # whether a fourth would have fitted.
    occupancy = bed.session.execute(
        text(
            "SELECT count(*) FROM enrollments WHERE tenant_id = :tenant "
            "AND status = 'ACTIVE' AND current_group_id = :group"
        ),
        {"tenant": bed.tenant_id, "group": result.path.group_id},
    ).scalar_one()
    assert occupancy == len(result.enrollments.all_ids)

