"""CAP-04 — the occupied-seat count (OD-G7), at the persistence boundary.

OD-G7 (owner decision, recorded in ``verification/EDUNOVA_PRODUCT_TRUTH_V3.md``
row G-7): a seat in a group is occupied when — and only when — the enrollment's
status is ``ACTIVE`` **and** its ``current_group_id`` is that group.

These tests are the proof of that predicate and of the four reinterpretations
the decision forbids: non-terminal status, ``TERMINAL_STORAGE_STATUSES``, an
open ``enrollment_group_assignments`` row, and a bare ``current_group_id``.
They also prove the count is resolved by SQL ``COUNT`` rather than by loading a
roster and measuring it in Python.
"""

from contextlib import contextmanager

from sqlalchemy import event

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus
from app.infrastructure.persistence.enrollment.enrollment_repository import (
    SqlAlchemyEnrollmentRepository,
)

GROUP = "g-occupied"
OTHER_GROUP = "g-other"


def _persist(repo, session, *, student_id, group_id=GROUP, status=None, tenant="tenant-1"):
    """One enrollment in ``group_id``, driven to ``status`` through the domain.

    Statuses are reached by the aggregate's own transitions (never by writing a
    status token straight to the row), so every fixture here is a state the
    lifecycle can actually produce (ADR-029 §7.2).
    """
    initial = (
        status
        if status in EnrollmentStatus.INITIAL_STATES
        else EnrollmentStatus.PENDING
    )
    enrollment = Enrollment.create(
        subject_id="subj-1",
        program_id="prog-1",
        level_id="lvl-1",
        tenant_id=tenant,
        student_id=student_id,
        group_id=group_id,
        level_code="LVL-1",
        initial_status=initial,
    )
    if status is not None and status not in EnrollmentStatus.INITIAL_STATES:
        enrollment.activate()
        if status == EnrollmentStatus.PAUSED:
            enrollment.pause()
        elif status == EnrollmentStatus.PROMOTED:
            enrollment.promote("LVL-2")
        elif status == EnrollmentStatus.TRANSFERRED:
            enrollment.transfer(OTHER_GROUP)
        elif status == EnrollmentStatus.WITHDRAWN:
            enrollment.withdraw()
        elif status == EnrollmentStatus.FAILED:
            enrollment.fail()
        elif status == EnrollmentStatus.CANCELLED:
            enrollment.pause()
            enrollment.cancel()
        elif status == EnrollmentStatus.COMPLETED:
            enrollment.complete()
        elif status != EnrollmentStatus.ACTIVE:
            raise AssertionError(f"unhandled status {status}")
    enrollment.pull_events()
    repo.add(enrollment)
    session.flush()
    return enrollment


@contextmanager
def _captured_sql(engine):
    """Every statement the engine executes inside the block (CAP-01 precedent)."""
    captured: list[tuple[str, object]] = []

    def before_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ):
        del conn, cursor, context, executemany
        captured.append((statement, parameters))

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        yield captured
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)


class TestGroupOccupancyPredicate:
    """OD-G7's predicate, status by status."""

    def test_empty_group_counts_zero(self, repo):
        # Proof 1 — nothing enrolled anywhere, so no seat is occupied. A group
        # with no rows is 0, not an error and not None.
        assert repo.count_active_in_group(group_id=GROUP) == 0

    def test_counts_active_enrollments_in_the_group(self, repo, session):
        # Proof 2 — the count is the number of ACTIVE enrollments whose current
        # group is this one, and it tracks each new one.
        _persist(repo, session, student_id="s1", status=EnrollmentStatus.ACTIVE)
        assert repo.count_active_in_group(group_id=GROUP) == 1

        _persist(repo, session, student_id="s2", status=EnrollmentStatus.ACTIVE)
        _persist(repo, session, student_id="s3", status=EnrollmentStatus.ACTIVE)
        assert repo.count_active_in_group(group_id=GROUP) == 3

    def test_initial_statuses_do_not_occupy_a_seat(self, repo, session):
        # Proof 3 — PENDING / WAITING_PLACEMENT / WAITING_PAYMENT are placed in
        # the group but not ACTIVE, so they hold no seat. This is also the proof
        # that "non-terminal status" is NOT the rule: all three are non-terminal.
        _persist(repo, session, student_id="s1", status=EnrollmentStatus.PENDING)
        _persist(
            repo, session, student_id="s2",
            status=EnrollmentStatus.WAITING_PLACEMENT,
        )
        _persist(
            repo, session, student_id="s3",
            status=EnrollmentStatus.WAITING_PAYMENT,
        )
        assert repo.count_active_in_group(group_id=GROUP) == 0

    def test_paused_does_not_occupy_a_seat(self, repo, session):
        # Proof 4 — PAUSED is the decision's sharpest edge: the enrollment is
        # non-terminal and still carries this group, and it still does not
        # occupy a seat. Only the ACTIVE row is counted.
        _persist(repo, session, student_id="s1", status=EnrollmentStatus.PAUSED)
        _persist(repo, session, student_id="s2", status=EnrollmentStatus.ACTIVE)
        assert repo.count_active_in_group(group_id=GROUP) == 1

    def test_terminal_statuses_do_not_occupy_a_seat(self, repo, session):
        # Proof 5 — every terminal status vacates the seat. None of the six
        # transitions clears ``current_group_id`` (the entity keeps it for the
        # event payload), so these rows are exactly the trap that "presence of
        # current_group_id alone" would fall into.
        for index, terminal in enumerate(sorted(EnrollmentStatus.terminal_statuses())):
            _persist(repo, session, student_id=f"s{index}", status=terminal)
        assert repo.count_active_in_group(group_id=GROUP) == 0

    def test_history_row_left_open_does_not_occupy_a_seat(self, repo, session):
        # The fourth forbidden reinterpretation: assignment history is not
        # consulted. A withdrawn enrollment keeps an OPEN assignment row
        # (``ended_at IS NULL``) because only a re-assignment closes one — so a
        # count built on ``ended_at`` would report a seat here. It reports none.
        enrollment = _persist(
            repo, session, student_id="s1", status=EnrollmentStatus.WITHDRAWN,
        )
        assignments = repo.list_assignments(enrollment.id)
        assert [a.group_id for a in assignments] == [GROUP]
        assert assignments[0].ended_at is None
        assert repo.count_active_in_group(group_id=GROUP) == 0


class TestGroupOccupancyScope:
    def test_other_tenants_active_enrollments_are_not_counted(self, session):
        # Proof 6a — tenant isolation. Same group id, two tenants: each
        # repository counts only its own rows, and the count is scoped by the
        # repository's tenant, never by a caller-supplied one.
        tenant_1 = SqlAlchemyEnrollmentRepository(session, tenant_id="tenant-1")
        tenant_2 = SqlAlchemyEnrollmentRepository(session, tenant_id="tenant-2")
        _persist(tenant_1, session, student_id="s1", status=EnrollmentStatus.ACTIVE)
        _persist(
            tenant_2, session, student_id="s2",
            status=EnrollmentStatus.ACTIVE, tenant="tenant-2",
        )
        _persist(
            tenant_2, session, student_id="s3",
            status=EnrollmentStatus.ACTIVE, tenant="tenant-2",
        )

        assert tenant_1.count_active_in_group(group_id=GROUP) == 1
        assert tenant_2.count_active_in_group(group_id=GROUP) == 2

    def test_other_groups_active_enrollments_are_not_counted(self, repo, session):
        # Proof 6b — group isolation. Only the named group is counted; a
        # neighbouring group's ACTIVE rows are invisible to it and vice versa.
        _persist(repo, session, student_id="s1", status=EnrollmentStatus.ACTIVE)
        _persist(
            repo, session, student_id="s2",
            group_id=OTHER_GROUP, status=EnrollmentStatus.ACTIVE,
        )
        _persist(
            repo, session, student_id="s3",
            group_id=OTHER_GROUP, status=EnrollmentStatus.ACTIVE,
        )

        assert repo.count_active_in_group(group_id=GROUP) == 1
        assert repo.count_active_in_group(group_id=OTHER_GROUP) == 2

    def test_unplaced_enrollments_are_not_counted(self, repo, session):
        # An enrollment with no group belongs to no group's count. It cannot be
        # ACTIVE either — the aggregate refuses to activate without a group
        # (ADR-029: "A group must be assigned before activating") — so an
        # unplaced row can never occupy a seat anywhere.
        _persist(repo, session, student_id="s1", group_id=None,
                 status=EnrollmentStatus.PENDING)
        assert repo.count_active_in_group(group_id=GROUP) == 0


class TestGroupOccupancyIsCountedByTheDatabase:
    def test_count_is_a_sql_count_and_transfers_no_rows(self, repo, session, engine):
        # Proof 7 — the number is computed by the database. The statement is a
        # COUNT over ``enrollments`` carrying the tenant, the group and ACTIVE
        # as bound parameters; it selects no enrollment columns, so no roster is
        # materialized and nothing is measured with len() in Python.
        for index in range(5):
            _persist(
                repo, session, student_id=f"s{index}",
                status=EnrollmentStatus.ACTIVE,
            )
        session.commit()

        with _captured_sql(engine) as captured:
            assert repo.count_active_in_group(group_id=GROUP) == 5

        selects = [
            statement
            for statement, _ in captured
            if statement.lstrip().upper().startswith("SELECT")
        ]
        assert len(selects) == 1, selects
        statement = selects[0]
        assert "count(" in statement.lower()
        assert "FROM enrollments" in statement
        # No enrollment column travels — a COUNT projection only.
        assert "enrollments.student_id" not in statement
        assert "enrollments.id" not in statement
        # The assignment history table is not joined (OD-G7 forbids that rule).
        assert "enrollment_group_assignments" not in statement
        # One statement, so no N+1 and no per-row round trip.
        assert len(captured) == 1, captured

    def test_bound_parameters_are_tenant_group_and_active(
        self, repo, session, engine
    ):
        # The predicate is bound, not interpolated, and it is exactly the three
        # OD-G7 terms: this tenant, this group, ACTIVE. No terminal-status list
        # appears in the statement, so ``TERMINAL_STORAGE_STATUSES`` is not the
        # rule being applied.
        _persist(repo, session, student_id="s1", status=EnrollmentStatus.ACTIVE)
        session.commit()

        with _captured_sql(engine) as captured:
            repo.count_active_in_group(group_id=GROUP)

        statement, parameters = captured[0]
        bound = (
            list(parameters.values())
            if isinstance(parameters, dict)
            else list(parameters)
        )
        assert sorted(bound) == sorted(["tenant-1", GROUP, "ACTIVE"])
        for terminal in EnrollmentStatus.terminal_statuses():
            assert terminal not in statement
        assert "PAUSED" not in statement


