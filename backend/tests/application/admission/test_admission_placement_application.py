"""ACT-24 — placement application handlers (ADR-033 §20.6/§20.8, Amendment A2).

Covers the three commands and the three queries: schedule, record, override; the
tests of a request, the result of a test, the override trail of a result.

Four assertions here are the ones plan ACT-24 field 11 names explicitly, and each
is written against observable state rather than against the handler's shape:

* **recording a result mutates no enrollment** — the enrollment table is read
  before and after and is byte-identical, and no handler is even *able* to write
  one (E-1: Admission may not write enrollment persistence);
* **an override leaves the recommendation row unchanged** — ``recommended_
  level_id`` is re-read from the result after the override and still holds the
  recommended level (§20.6: an override "is recorded *beside* it");
* **404 parity everywhere** — a foreign-tenant request, test, result or level is
  indistinguishable from a missing one, so no handler leaks another school's
  existence (ID-008A); and
* **no derivation** — a result recorded with an unparseable ``raw_outcome``
  succeeds unchanged, and a result recorded *without* a level is refused rather
  than defaulted (§20.6: "not a default").

The gate itself is deliberately absent: §20.7 gives the confirmation
precondition to ACT-25, so nothing here computes whether a request's placement
requirement is satisfied.
"""

from __future__ import annotations

from datetime import date, datetime

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.application.admission.commands import (
    OverridePlacementLevelCommand,
    RecordPlacementResultCommand,
    SchedulePlacementTestCommand,
)
from app.application.admission.handlers import (
    GetPlacementResultHandler,
    ListPlacementLevelOverridesHandler,
    ListPlacementTestsHandler,
    OverridePlacementLevelHandler,
    RecordPlacementResultHandler,
    SchedulePlacementTestHandler,
)
from app.application.admission.queries import (
    GetPlacementResultQuery,
    ListPlacementLevelOverridesQuery,
    ListPlacementTestsQuery,
)
from app.db.base import Base
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.events.placement_level_overridden import (
    PlacementLevelOverridden,
)
from app.domains.admission.events.placement_test_completed import (
    PlacementTestCompleted,
)
from app.domains.admission.events.placement_test_scheduled import (
    PlacementTestScheduled,
)
from app.domains.admission.identifiers import PlacementTestId
from app.domains.admission.value_objects import AdmissionStatus
from app.domains.admission.value_objects.applicant import Applicant
from app.domains.admission.value_objects.placement_test_status import (
    PlacementTestStatus,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.admission.admission_placement_level_overrides_table import (  # noqa: E501
    admission_placement_level_overrides_table as overrides_table,
)
from app.infrastructure.persistence.admission.admission_placement_results_table import (  # noqa: E501
    admission_placement_results_table as results_table,
)
from app.infrastructure.persistence.admission.admission_placement_tests_table import (  # noqa: E501
    admission_placement_tests_table as tests_table,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)
from app.infrastructure.persistence.admission.admission_requests_table import (
    admission_requests_table,
)
from app.infrastructure.persistence.admission.placement_level_override_repository import (  # noqa: E501
    SqlAlchemyPlacementLevelOverrideRepository,
)
from app.infrastructure.persistence.admission.placement_result_repository import (
    SqlAlchemyPlacementResultRepository,
)
from app.infrastructure.persistence.admission.placement_test_repository import (
    SqlAlchemyPlacementTestRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.curriculum import Curriculum
from app.models.level import Level
from app.models.program import Program
from app.repositories.level_repository import LevelRepository
from app.repositories.program_repository import ProgramRepository

TENANT = "tenant-a"
OTHER = "tenant-b"


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    # Greenfield Admission core tables are not on Base.metadata (§11).
    admission_requests_table.create(engine)
    tests_table.create(engine)
    results_table.create(engine)
    overrides_table.create(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


@pytest.fixture
def publisher():
    return InMemoryEventPublisher()


def _capture(publisher, event_cls):
    captured = []
    publisher.subscribe(event_cls, captured.append)
    return captured


def _seed_refs(session, tenant=TENANT, *, requires_placement_test=True) -> None:
    """One program (carrying the ACT-23 flag), its curriculum and two levels —
    the recommended one and the one an override moves to."""
    s = Session(session.get_bind())
    try:
        s.add_all(
            [
                Program(
                    id=f"prog-{tenant}", school_id=tenant, tenant_id=tenant,
                    version=1, code="P1", name="Prog",
                    requires_placement_test=requires_placement_test,
                ),
                Curriculum(
                    id=f"cur-{tenant}", school_id=tenant, tenant_id=tenant,
                    version=1, program_id=f"prog-{tenant}", code="CUR",
                    name="Default",
                ),
                Level(
                    id=f"lvl-{tenant}-1", school_id=tenant, tenant_id=tenant,
                    version=1, curriculum_id=f"cur-{tenant}", code="L1",
                    name="Level One",
                ),
                Level(
                    id=f"lvl-{tenant}-2", school_id=tenant, tenant_id=tenant,
                    version=1, curriculum_id=f"cur-{tenant}", code="L2",
                    name="Level Two",
                ),
            ]
        )
        s.commit()
    finally:
        s.close()


def _seed_request(session, tenant=TENANT) -> AdmissionRequest:
    request = AdmissionRequest.create(
        tenant_id=tenant,
        applicant=Applicant(first_name="Ada", last_name="Lovelace"),
        program_id=f"prog-{tenant}",
        level_id=f"lvl-{tenant}-1",
    )
    request.pull_events()
    SqlAlchemyAdmissionRequestRepository(session, tenant_id=tenant).add(request)
    session.commit()
    return request


def _assert_failure(result, code):
    assert result.is_failure
    failure = result.error_or_none()
    assert failure.code == code, failure


# --- handler factories ----------------------------------------------------


def _schedule_handler(session, publisher, tenant=TENANT):
    return SchedulePlacementTestHandler(
        SqlAlchemyAdmissionRequestRepository(session, tenant_id=tenant),
        SqlAlchemyPlacementTestRepository(session, tenant_id=tenant),
        ProgramRepository(session),
        SessionUnitOfWork(session),
        publisher,
    )


def _record_handler(session, publisher, tenant=TENANT):
    return RecordPlacementResultHandler(
        SqlAlchemyPlacementTestRepository(session, tenant_id=tenant),
        SqlAlchemyPlacementResultRepository(session, tenant_id=tenant),
        LevelRepository(session),
        SessionUnitOfWork(session),
        publisher,
    )


def _override_handler(session, publisher, tenant=TENANT):
    return OverridePlacementLevelHandler(
        SqlAlchemyPlacementResultRepository(session, tenant_id=tenant),
        SqlAlchemyPlacementLevelOverrideRepository(session, tenant_id=tenant),
        LevelRepository(session),
        SessionUnitOfWork(session),
        publisher,
    )


def _schedule(session, publisher, request_id, tenant=TENANT, **kw):
    return _schedule_handler(session, publisher, tenant).handle(
        SchedulePlacementTestCommand(
            tenant_id=tenant, request_id=request_id, **kw
        )
    )


def _record(session, publisher, test_id, tenant=TENANT, **kw):
    kw.setdefault("recommended_level_id", f"lvl-{tenant}-1")
    return _record_handler(session, publisher, tenant).handle(
        RecordPlacementResultCommand(
            tenant_id=tenant, placement_test_id=test_id, **kw
        )
    )


def _override(session, publisher, result_id, tenant=TENANT, **kw):
    kw.setdefault("overridden_to_level_id", f"lvl-{tenant}-2")
    return _override_handler(session, publisher, tenant).handle(
        OverridePlacementLevelCommand(
            tenant_id=tenant, placement_result_id=result_id, **kw
        )
    )


def _scheduled_test(session, publisher, tenant=TENANT):
    _seed_refs(session, tenant)
    request = _seed_request(session, tenant)
    result = _schedule(session, publisher, str(request.id), tenant)
    assert not result.is_failure, result.error_or_none()
    return request, result.unwrap()


def _recorded_result(session, publisher, tenant=TENANT, **kw):
    request, test = _scheduled_test(session, publisher, tenant)
    result = _record(session, publisher, test.id, tenant, **kw)
    assert not result.is_failure, result.error_or_none()
    return request, test, result.unwrap()


class TestSchedulePlacementTest:
    def test_scheduling_records_the_program_flag_actually_used(
        self, session, publisher
    ) -> None:
        """§20.5 rule 2 — the flag is read through the frozen Program reader and
        **stored**, so flipping ``requires_placement_test`` tomorrow cannot
        retro-explain a test scheduled today."""
        _, test = _scheduled_test(session, publisher)
        assert test.requires_flag_at_scheduling is True
        assert test.status is PlacementTestStatus.SCHEDULED
        assert test.program_id == f"prog-{TENANT}"

    def test_the_program_id_comes_from_the_request_not_the_client(
        self, session, publisher
    ) -> None:
        """``SchedulePlacementTestCommand`` has no ``program_id`` field: a
        client-asserted program could name one the applicant never applied to."""
        assert not hasattr(
            SchedulePlacementTestCommand(tenant_id=TENANT, request_id="r"),
            "program_id",
        )
        request, test = _scheduled_test(session, publisher)
        assert test.admission_request_id == str(request.id)
        assert test.program_id == f"prog-{TENANT}"

    def test_scheduling_is_permitted_when_the_flag_is_false(
        self, session, publisher
    ) -> None:
        """§20.5 rule 4 — "a placement record on a Program that does not require
        one is valid data and gates nothing". So the handler refuses nothing on
        the strength of the flag and records ``False`` honestly."""
        _seed_refs(session, requires_placement_test=False)
        request = _seed_request(session)
        result = _schedule(session, publisher, str(request.id))
        assert not result.is_failure, result.error_or_none()
        assert result.unwrap().requires_flag_at_scheduling is False

    def test_a_scheduled_date_is_optional_and_never_defaulted(
        self, session, publisher
    ) -> None:
        """§20.6 — nullable, and inventing "today" would be scheduling policy no
        source ratifies."""
        _, without = _scheduled_test(session, publisher)
        assert without.scheduled_date is None

        request = _seed_request(session)
        result = _schedule(
            session, publisher, str(request.id), scheduled_date=date(2026, 9, 1)
        )
        assert result.unwrap().scheduled_date == date(2026, 9, 1)

    def test_scheduling_leaves_the_request_untouched(
        self, session, publisher
    ) -> None:
        """§20.7 — placement is a **precondition of a transition, not a state**.
        No status change, no version bump, no history row."""
        _seed_refs(session)
        request = _seed_request(session)
        before = session.execute(
            select(admission_requests_table).where(
                admission_requests_table.c.id == str(request.id)
            )
        ).mappings().one()

        assert not _schedule(session, publisher, str(request.id)).is_failure

        after = session.execute(
            select(admission_requests_table).where(
                admission_requests_table.c.id == str(request.id)
            )
        ).mappings().one()
        assert dict(after) == dict(before)
        assert after["status"] == AdmissionStatus.NEW.value

    def test_scheduling_publishes_the_scheduled_event_post_commit(
        self, session, publisher
    ) -> None:
        captured = _capture(publisher, PlacementTestScheduled)
        _, test = _scheduled_test(session, publisher)
        assert len(captured) == 1
        event = captured[0]
        assert event.placement_test_id == test.id
        assert event.requires_flag_at_scheduling is True
        # The applicant is reached, never copied (R-4).
        assert not hasattr(event, "first_name")
        assert not hasattr(event, "applicant")

    def test_a_missing_request_is_404(self, session, publisher) -> None:
        _seed_refs(session)
        _assert_failure(_schedule(session, publisher, "nope"), "NOT_FOUND")

    def test_a_foreign_request_is_404_not_403(self, session, publisher) -> None:
        """ID-008A parity — a foreign request is indistinguishable from a
        missing one at the handler layer, so nothing leaks its existence."""
        _seed_refs(session, OTHER)
        foreign = _seed_request(session, OTHER)
        _seed_refs(session, TENANT)
        _assert_failure(
            _schedule(session, publisher, str(foreign.id), TENANT), "NOT_FOUND"
        )

    def test_a_request_whose_program_is_foreign_is_404(
        self, session, publisher
    ) -> None:
        """The Program probe carries the same same-tenant parity as every other
        cross-BC reference read (R-2 / ADR-028 §9)."""
        _seed_refs(session, OTHER)
        request = AdmissionRequest.create(
            tenant_id=TENANT,
            applicant=Applicant(first_name="Ada", last_name="Lovelace"),
            program_id=f"prog-{OTHER}",
            level_id=f"lvl-{OTHER}-1",
        )
        request.pull_events()
        SqlAlchemyAdmissionRequestRepository(session, tenant_id=TENANT).add(
            request
        )
        session.commit()
        _assert_failure(
            _schedule(session, publisher, str(request.id)), "NOT_FOUND"
        )

    def test_several_tests_may_exist_and_none_is_marked_current(
        self, session, publisher
    ) -> None:
        """§20.6 permits multiple rows per request — forbidding it would need a
        constraint no source justifies. But "permission by silence is not
        authorization to build a retake flow" (§20.10 item 1), so no DTO field
        marks one as current, an attempt number or a retake."""
        _, first = _scheduled_test(session, publisher)
        second = _schedule(
            session, publisher, first.admission_request_id
        ).unwrap()
        assert first.id != second.id
        for field in ("is_current", "attempt_number", "retake", "sequence"):
            assert not hasattr(first, field), field


class TestRecordPlacementResult:
    def test_recording_stores_the_level_and_completes_the_test(
        self, session, publisher
    ) -> None:
        _, test, result = _recorded_result(
            session, publisher, raw_outcome="spoke fluently, hesitant writing"
        )
        assert result.recommended_level_id == f"lvl-{TENANT}-1"
        assert result.raw_outcome == "spoke fluently, hesitant writing"
        assert result.placement_test_id == test.id

        reloaded = SqlAlchemyPlacementTestRepository(
            session, tenant_id=TENANT
        ).get_by_id(PlacementTestId(test.id))
        assert reloaded is not None
        assert reloaded.status is PlacementTestStatus.COMPLETED

    def test_recording_mutates_no_enrollment(self, session, publisher) -> None:
        """ACT-24 field 12, the load-bearing acceptance criterion: "a result
        never automatically mutates enrollment".

        Asserted against the enrollment table itself, before and after. The
        handler is not merely observed to skip enrollment — it holds no
        enrollment repository and E-1 forbids Admission to write enrollment
        persistence at all, so there is no code path for it to take."""
        before = session.execute(
            text("SELECT COUNT(*) FROM enrollments")
        ).scalar()

        _, _, result = _recorded_result(session, publisher)

        after = session.execute(
            text("SELECT COUNT(*) FROM enrollments")
        ).scalar()
        assert after == before == 0
        # And nothing on the way out even names an enrollment or a group.
        for field in ("enrollment_id", "group_id", "student_id", "applied"):
            assert not hasattr(result, field), field
        assert not hasattr(RecordPlacementResultHandler, "_enrollments")

    def test_the_recommended_level_is_required_and_never_defaulted(
        self, session, publisher
    ) -> None:
        """§20.6 — "no derivation logic may be written … not a default". An empty
        level is refused rather than filled in from anywhere."""
        _, test = _scheduled_test(session, publisher)
        _assert_failure(
            _record(session, publisher, test.id, recommended_level_id=""),
            "NOT_FOUND",
        )

    def test_the_raw_outcome_is_free_text_and_never_parsed(
        self, session, publisher
    ) -> None:
        """§20.6 — "**Not a score, not a grade, not a band**". Text that *looks*
        like a score is stored verbatim and changes nothing: no level is derived
        from it, and the recommended level stays the one that was entered."""
        _, _, result = _recorded_result(
            session, publisher, raw_outcome="92/100 — band A2"
        )
        assert result.raw_outcome == "92/100 — band A2"
        assert result.recommended_level_id == f"lvl-{TENANT}-1"
        for field in ("score", "band", "grade", "percentage", "pass_fail"):
            assert not hasattr(result, field), field

    def test_a_second_result_for_one_test_is_409(
        self, session, publisher
    ) -> None:
        """``uq_placement_result_per_test`` (§20.6 item 3), refused ahead of the
        constraint so the caller gets 409 rather than an IntegrityError."""
        _, test, _ = _recorded_result(session, publisher)
        _assert_failure(
            _record(session, publisher, test.id, recommended_level_id=f"lvl-{TENANT}-2"),
            "CONFLICT",
        )

    def test_recording_publishes_the_completed_event_without_the_outcome(
        self, session, publisher
    ) -> None:
        """§20.8 releases ``PlacementTestCompleted`` and it carries no outcome:
        an event bearing the recommended level would let a consumer act on it,
        and a result mutates nothing automatically (field 12)."""
        captured = _capture(publisher, PlacementTestCompleted)
        _, test, _ = _recorded_result(session, publisher)
        assert len(captured) == 1
        assert captured[0].placement_test_id == test.id
        assert not hasattr(captured[0], "recommended_level_id")
        assert not hasattr(captured[0], "raw_outcome")

    def test_a_missing_test_is_404(self, session, publisher) -> None:
        _seed_refs(session)
        _assert_failure(_record(session, publisher, "nope"), "NOT_FOUND")

    def test_a_foreign_test_is_404(self, session, publisher) -> None:
        _, foreign = _scheduled_test(session, publisher, OTHER)
        _seed_refs(session, TENANT)
        _assert_failure(
            _record(
                session, publisher, foreign.id, TENANT,
                recommended_level_id=f"lvl-{TENANT}-1",
            ),
            "NOT_FOUND",
        )

    def test_a_foreign_level_is_404(self, session, publisher) -> None:
        _seed_refs(session, OTHER)
        _, test = _scheduled_test(session, publisher, TENANT)
        _assert_failure(
            _record(
                session, publisher, test.id,
                recommended_level_id=f"lvl-{OTHER}-1",
            ),
            "NOT_FOUND",
        )

    def test_a_completed_test_cannot_be_recorded_again(
        self, session, publisher
    ) -> None:
        """The SCHEDULED guard maps to CONFLICT -> 409: §20.6's "three states,
        linear, no branch" leaves no edge out of a terminal state. Reached here
        by deleting the result row so the get_by_test short-circuit is bypassed
        and the aggregate guard is what refuses."""
        _, test, result = _recorded_result(session, publisher)
        session.execute(
            text("DELETE FROM admission_placement_results WHERE id = :i"),
            {"i": result.id},
        )
        session.commit()
        _assert_failure(_record(session, publisher, test.id), "CONFLICT")


class TestOverridePlacementLevel:
    def test_an_override_is_recorded_beside_the_recommendation(
        self, session, publisher
    ) -> None:
        """OD-2's "management may override", implemented as §20.6 requires.

        The override names the chosen level; the recommendation row is re-read
        afterwards and still holds the recommended level. This is ACT-24 field
        15's named failure mode — "rewriting ``recommended_level_id`` on
        override … destroys the audit trail" — asserted directly."""
        _, _, result = _recorded_result(session, publisher)
        before = session.execute(
            select(results_table).where(results_table.c.id == result.id)
        ).mappings().one()

        override = _override(
            session, publisher, result.id, reason="parent request"
        ).unwrap()

        assert override.overridden_to_level_id == f"lvl-{TENANT}-2"
        assert override.placement_result_id == result.id
        assert override.reason == "parent request"

        after = session.execute(
            select(results_table).where(results_table.c.id == result.id)
        ).mappings().one()
        assert after["recommended_level_id"] == f"lvl-{TENANT}-1"
        assert dict(after) == dict(before)

        # And re-reading through the query returns the recommendation, not the
        # override: substituting it would undo §20.6 on the way out.
        read = GetPlacementResultHandler(
            SqlAlchemyPlacementTestRepository(session, tenant_id=TENANT),
            SqlAlchemyPlacementResultRepository(session, tenant_id=TENANT),
        ).handle(
            GetPlacementResultQuery(
                tenant_id=TENANT, placement_test_id=result.placement_test_id
            )
        ).unwrap()
        assert read.recommended_level_id == f"lvl-{TENANT}-1"

    def test_the_handler_holds_no_way_to_update_the_result(
        self, session, publisher
    ) -> None:
        """The structural half of the same rule: the result repository the
        handler is given has no ``update``, so the rewrite is not merely
        avoided — it is unreachable."""
        assert not hasattr(SqlAlchemyPlacementResultRepository, "update")
        assert not hasattr(SqlAlchemyPlacementLevelOverrideRepository, "update")
        assert not hasattr(SqlAlchemyPlacementLevelOverrideRepository, "remove")

    def test_an_override_mutates_no_enrollment(
        self, session, publisher
    ) -> None:
        """ACT-24 field 14 — "nothing executes". The override enrolls nobody and
        moves no group; the recommended level remains advisory."""
        _, _, result = _recorded_result(session, publisher)
        _override(session, publisher, result.id)
        assert (
            session.execute(text("SELECT COUNT(*) FROM enrollments")).scalar()
            == 0
        )

    def test_a_reason_is_optional(self, session, publisher) -> None:
        """§20.6 tables ``reason`` nullable — requiring a justification would
        invent a rule the owner has not ratified."""
        _, _, result = _recorded_result(session, publisher)
        assert _override(session, publisher, result.id).unwrap().reason is None

    def test_overriding_to_the_recommended_level_is_permitted(
        self, session, publisher
    ) -> None:
        """No source forbids it, and refusing it would require comparing the two
        levels — a step toward the mapping §20.6 forbids."""
        _, _, result = _recorded_result(session, publisher)
        override = _override(
            session, publisher, result.id,
            overridden_to_level_id=f"lvl-{TENANT}-1",
        )
        assert not override.is_failure, override.error_or_none()

    def test_the_override_event_carries_the_chosen_level_only(
        self, session, publisher
    ) -> None:
        captured = _capture(publisher, PlacementLevelOverridden)
        _, _, result = _recorded_result(session, publisher)
        override = _override(
            session, publisher, result.id, reason="parent request"
        ).unwrap()
        assert len(captured) == 1
        event = captured[0]
        assert event.placement_level_override_id == override.id
        assert event.overridden_to_level_id == f"lvl-{TENANT}-2"
        # Not the recommendation it stands beside, and not the free-text reason.
        assert not hasattr(event, "recommended_level_id")
        assert not hasattr(event, "previous_level_id")
        assert not hasattr(event, "reason")

    def test_a_missing_result_is_404(self, session, publisher) -> None:
        _seed_refs(session)
        _assert_failure(_override(session, publisher, "nope"), "NOT_FOUND")

    def test_a_foreign_result_is_404(self, session, publisher) -> None:
        _, _, foreign = _recorded_result(session, publisher, OTHER)
        _seed_refs(session, TENANT)
        _assert_failure(
            _override(
                session, publisher, foreign.id, TENANT,
                overridden_to_level_id=f"lvl-{TENANT}-2",
            ),
            "NOT_FOUND",
        )

    def test_a_foreign_level_is_404(self, session, publisher) -> None:
        _seed_refs(session, OTHER)
        _, _, result = _recorded_result(session, publisher, TENANT)
        _assert_failure(
            _override(
                session, publisher, result.id,
                overridden_to_level_id=f"lvl-{OTHER}-2",
            ),
            "NOT_FOUND",
        )


def _list_tests(session, request_id, tenant=TENANT):
    return ListPlacementTestsHandler(
        SqlAlchemyAdmissionRequestRepository(session, tenant_id=tenant),
        SqlAlchemyPlacementTestRepository(session, tenant_id=tenant),
    ).handle(ListPlacementTestsQuery(tenant_id=tenant, request_id=request_id))


def _get_result(session, placement_test_id, tenant=TENANT):
    return GetPlacementResultHandler(
        SqlAlchemyPlacementTestRepository(session, tenant_id=tenant),
        SqlAlchemyPlacementResultRepository(session, tenant_id=tenant),
    ).handle(
        GetPlacementResultQuery(
            tenant_id=tenant, placement_test_id=placement_test_id
        )
    )


def _list_overrides(session, placement_result_id, tenant=TENANT):
    return ListPlacementLevelOverridesHandler(
        SqlAlchemyPlacementResultRepository(session, tenant_id=tenant),
        SqlAlchemyPlacementLevelOverrideRepository(session, tenant_id=tenant),
    ).handle(
        ListPlacementLevelOverridesQuery(
            tenant_id=tenant, placement_result_id=placement_result_id
        )
    )


class TestPlacementReads:
    def test_the_tests_of_a_request_come_back_unreduced(
        self, session, publisher
    ) -> None:
        """§20.7 gives the gate to ACT-25 — so no "current" test is selected and
        no satisfaction flag is computed on the way out."""
        _, first = _scheduled_test(session, publisher)
        second = _schedule(
            session, publisher, first.admission_request_id
        ).unwrap()
        listed = _list_tests(session, first.admission_request_id).unwrap()
        assert {t.id for t in listed} == {first.id, second.id}
        # Nothing is dropped, flagged or ranked on the way out.
        for dto in listed:
            assert not hasattr(dto, "is_satisfied")
            assert not hasattr(dto, "is_current")

    def test_listing_tests_of_a_foreign_request_is_404(
        self, session, publisher
    ) -> None:
        request, _ = _scheduled_test(session, publisher, OTHER)
        _assert_failure(_list_tests(session, str(request.id), TENANT), "NOT_FOUND")

    def test_a_scheduled_test_has_no_result_yet(
        self, session, publisher
    ) -> None:
        """404 rather than an empty body: §20.6 gives a SCHEDULED or CANCELLED
        test no result row, and inventing an empty one would need a default
        level."""
        _, test = _scheduled_test(session, publisher)
        _assert_failure(_get_result(session, test.id), "NOT_FOUND")

    def test_the_result_of_a_test_reads_back_verbatim(
        self, session, publisher
    ) -> None:
        _, test, recorded = _recorded_result(
            session, publisher, raw_outcome="hesitant writing"
        )
        read = _get_result(session, test.id).unwrap()
        assert read.id == recorded.id
        assert read.recommended_level_id == f"lvl-{TENANT}-1"
        assert read.raw_outcome == "hesitant writing"

    def test_reading_the_result_of_a_foreign_test_is_404(
        self, session, publisher
    ) -> None:
        _, foreign, _ = _recorded_result(session, publisher, OTHER)
        _assert_failure(_get_result(session, foreign.id, TENANT), "NOT_FOUND")

    def test_the_override_trail_keeps_every_row_and_reduces_nothing(
        self, session, publisher
    ) -> None:
        """The trail is the *only* surface an override has (append-only, no
        update, no delete), so a superseded override stays visible beside the one
        that followed it. Nothing computes an effective level from the two —
        §20.10 item 5 has not ruled a second override legitimate, so no code
        picks a winner. (Ordering is asserted at the repository layer, where
        ``decided_at`` can be pinned; two appends in one process can share a
        timestamp on a coarse clock.)"""
        _, _, result = _recorded_result(session, publisher)
        first = _override(
            session, publisher, result.id,
            overridden_to_level_id=f"lvl-{TENANT}-2",
        ).unwrap()
        second = _override(
            session, publisher, result.id,
            overridden_to_level_id=f"lvl-{TENANT}-1",
        ).unwrap()

        trail = _list_overrides(session, result.id).unwrap()
        assert len(trail) == 2
        assert {o.id for o in trail} == {first.id, second.id}
        assert {o.overridden_to_level_id for o in trail} == {
            f"lvl-{TENANT}-2",
            f"lvl-{TENANT}-1",
        }
        for override in trail:
            assert not hasattr(override, "effective_level_id")
            assert not hasattr(override, "is_current")
            assert not hasattr(override, "superseded_by")

    def test_a_result_with_no_override_reads_as_an_empty_trail(
        self, session, publisher
    ) -> None:
        _, _, result = _recorded_result(session, publisher)
        assert _list_overrides(session, result.id).unwrap() == []

    def test_listing_the_trail_of_a_foreign_result_is_404(
        self, session, publisher
    ) -> None:
        _, _, foreign = _recorded_result(session, publisher, OTHER)
        _assert_failure(_list_overrides(session, foreign.id, TENANT), "NOT_FOUND")

    def test_no_read_model_exposes_the_version(
        self, session, publisher
    ) -> None:
        """ADR-028 P4 — the ConcurrencyToken never crosses the API boundary. The
        tests and results tables carry ``version``; no DTO does."""
        _, test, _ = _recorded_result(session, publisher)
        listed = _list_tests(session, test.admission_request_id).unwrap()
        read = _get_result(session, test.id).unwrap()
        for dto in (*listed, read):
            assert not hasattr(dto, "version")



