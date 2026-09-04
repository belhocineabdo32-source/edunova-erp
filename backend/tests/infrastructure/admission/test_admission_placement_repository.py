"""ACT-24 — the three placement repositories: round-trip, tenant isolation,
ordering, the version guard, and the write paths that deliberately do not exist.

ADR-033 §20.6 (Amendment A2) items 2-4. Four properties are structural rather
than incidental here, and each has a test:

1. **Zero translation.** Every column round-trips unrenamed and unnormalized
   (ADR-027), including the sqlite 0/1 boolean.
2. **Tenant isolation.** Every read filters on ``tenant_id`` as well as the
   parent id, so a shared identifier cannot leak another school's placement
   record (TI-1 / ID-008A); unscoped writes are refused (ADR-028 §9).
3. **The recommendation is immutable.** The result repository has no ``update``,
   so ``recommended_level_id`` cannot be rewritten by anything — §20.6: "An
   override never rewrites ``recommended_level_id``; it is recorded *beside*
   it."
4. **The override table is append-only.** "**No UPDATE and no DELETE path may
   exist at any layer**" — so the class has exactly one write, and the test
   asserts the absence directly rather than trusting it.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.domains.admission.entities.placement_level_override import (
    PlacementLevelOverride,
)
from app.domains.admission.entities.placement_result import PlacementResult
from app.domains.admission.entities.placement_test import PlacementTest
from app.domains.admission.value_objects.placement_test_status import (
    PlacementTestStatus,
)
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.admission.admission_placement_level_overrides_table import (  # noqa: E501
    admission_placement_level_overrides_table as overrides_table,
)
from app.infrastructure.persistence.admission.admission_placement_results_table import (  # noqa: E501
    admission_placement_results_table as results_table,
)
from app.infrastructure.persistence.admission.admission_placement_tests_table import (  # noqa: E501
    admission_placement_tests_table as tests_table,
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

TENANT_A = "school-a"
TENANT_B = "school-b"
REQUEST = "req-1"
PROGRAM = "prog-1"
LEVEL_RECOMMENDED = "lvl-recommended"
LEVEL_OVERRIDE = "lvl-override"


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    tests_table.create(engine)
    results_table.create(engine)
    overrides_table.create(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


def _tests_repo(session, tenant=TENANT_A):
    return SqlAlchemyPlacementTestRepository(session, tenant_id=tenant)


def _results_repo(session, tenant=TENANT_A):
    return SqlAlchemyPlacementResultRepository(session, tenant_id=tenant)


def _overrides_repo(session, tenant=TENANT_A):
    return SqlAlchemyPlacementLevelOverrideRepository(session, tenant_id=tenant)


def _add_test(session, *, tenant=TENANT_A, request_id=REQUEST, **kw) -> PlacementTest:
    test = PlacementTest.schedule(
        tenant_id=tenant,
        admission_request_id=request_id,
        program_id=PROGRAM,
        requires_flag_at_scheduling=kw.pop("flag", True),
        **kw,
    )
    _tests_repo(session, tenant).add(test)
    session.commit()
    return test


def _add_result(session, test_id, *, tenant=TENANT_A, **kw) -> PlacementResult:
    result = PlacementResult.record(
        tenant_id=tenant,
        placement_test_id=test_id,
        recommended_level_id=kw.pop("level", LEVEL_RECOMMENDED),
        **kw,
    )
    _results_repo(session, tenant).add(result)
    session.commit()
    return result


def _add_override(
    session, result_id, *, tenant=TENANT_A, **kw
) -> PlacementLevelOverride:
    override = PlacementLevelOverride.record(
        tenant_id=tenant,
        placement_result_id=result_id,
        overridden_to_level_id=kw.pop("level", LEVEL_OVERRIDE),
        **kw,
    )
    _overrides_repo(session, tenant).add(override)
    session.commit()
    return override


class TestPlacementTestRepository:
    def test_a_test_round_trips_every_column(self, session) -> None:
        test = _add_test(session, scheduled_date=date(2026, 9, 1), created_by="u1")
        reloaded = _tests_repo(session).get_by_id(test.id)
        assert reloaded is not None
        assert reloaded.tenant_id == TENANT_A
        assert reloaded.admission_request_id == REQUEST
        assert reloaded.program_id == PROGRAM
        assert reloaded.requires_flag_at_scheduling is True
        assert reloaded.status is PlacementTestStatus.SCHEDULED
        assert reloaded.scheduled_date == date(2026, 9, 1)
        assert reloaded.created_by == "u1"
        assert reloaded.version == 1

    def test_the_flag_comes_back_as_a_bool_not_sqlite_one(self, session) -> None:
        """sqlite stores 0/1; the mapper re-asserts ``bool`` so no caller has to
        know which dialect it is talking to (ADR-027 zero translation)."""
        test = _add_test(session, flag=False)
        reloaded = _tests_repo(session).get_by_id(test.id)
        assert reloaded is not None
        assert reloaded.requires_flag_at_scheduling is False

    def test_list_by_request_is_tenant_scoped(self, session) -> None:
        _add_test(session, tenant=TENANT_A)
        _add_test(session, tenant=TENANT_B)
        assert len(_tests_repo(session).list_by_request(TENANT_A, REQUEST)) == 1
        assert (
            len(_tests_repo(session, TENANT_B).list_by_request(TENANT_B, REQUEST)) == 1
        )

    def test_list_by_request_is_oldest_first(self, session) -> None:
        first = _add_test(session)
        second = _add_test(session)
        # Reloaded so the ConcurrencyToken's base version matches the stored row
        # — the handler path always writes against an entity it has just read.
        reloaded_second = _tests_repo(session).get_by_id(second.id)
        assert reloaded_second is not None
        reloaded_second.created_at = first.created_at + timedelta(minutes=5)
        _tests_repo(session).update(reloaded_second)
        session.commit()
        ids = [str(t.id) for t in _tests_repo(session).list_by_request(TENANT_A, REQUEST)]
        assert ids == [str(first.id), str(second.id)]

    def test_completing_a_test_persists_and_bumps_the_version(self, session) -> None:
        test = _add_test(session)
        loaded = _tests_repo(session).get_by_id(test.id)
        assert loaded is not None
        loaded.complete()
        _tests_repo(session).update(loaded)
        session.commit()
        reloaded = _tests_repo(session).get_by_id(test.id)
        assert reloaded is not None
        assert reloaded.status is PlacementTestStatus.COMPLETED
        assert reloaded.version == 2

    def test_a_stale_version_conflicts(self, session) -> None:
        """The ConcurrencyToken guard (ADR-028 P4): the UPDATE matches on the
        base version, so a second writer holding a stale copy is refused.

        This is what makes "at most one result per test" hold under concurrency
        together with ``uq_placement_result_per_test`` — two simultaneous
        recordings both read the test at version 1 and the second is refused."""
        test = _add_test(session)
        stale = _tests_repo(session).get_by_id(test.id)
        winner = _tests_repo(session).get_by_id(test.id)
        assert stale is not None and winner is not None
        winner.complete()
        _tests_repo(session).update(winner)
        session.commit()
        stale.complete()
        with pytest.raises(ConflictError):
            _tests_repo(session).update(stale)

    def test_an_unscoped_repository_refuses_to_write(self, session) -> None:
        test = PlacementTest.schedule(
            tenant_id=TENANT_A,
            admission_request_id=REQUEST,
            program_id=PROGRAM,
            requires_flag_at_scheduling=True,
        )
        with pytest.raises(ValueError):
            SqlAlchemyPlacementTestRepository(session).add(test)
        with pytest.raises(ValueError):
            SqlAlchemyPlacementTestRepository(session).update(test)

    def test_there_is_no_remove(self, session) -> None:
        """§20.5 rule 3 — "A result already recorded is never deleted, whatever
        the flag says", and the test that produced it is kept with it."""
        assert not hasattr(SqlAlchemyPlacementTestRepository, "remove")
        assert not hasattr(SqlAlchemyPlacementTestRepository, "delete")


class TestPlacementResultRepository:
    def test_a_result_round_trips_every_column(self, session) -> None:
        test = _add_test(session)
        result = _add_result(
            session, str(test.id), raw_outcome="fluent speaker", recorded_by="u1"
        )
        reloaded = _results_repo(session).get_by_test(TENANT_A, str(test.id))
        assert reloaded is not None
        assert reloaded.id == result.id
        assert reloaded.recommended_level_id == LEVEL_RECOMMENDED
        assert reloaded.raw_outcome == "fluent speaker"
        assert reloaded.recorded_by == "u1"
        assert reloaded.recorded_at is not None

    def test_get_by_test_is_tenant_scoped(self, session) -> None:
        test_a = _add_test(session, tenant=TENANT_A)
        _add_result(session, str(test_a.id), tenant=TENANT_A)
        assert _results_repo(session, TENANT_B).get_by_test(
            TENANT_B, str(test_a.id)
        ) is None

    def test_a_second_result_for_one_test_is_refused_by_the_constraint(
        self, session
    ) -> None:
        """``uq_placement_result_per_test`` (§20.6 item 3) — declared inline on
        the core table so sqlite carries the same guarantee as PostgreSQL."""
        from sqlalchemy.exc import IntegrityError

        test = _add_test(session)
        _add_result(session, str(test.id))
        with pytest.raises(IntegrityError):
            _add_result(session, str(test.id), level="lvl-other")
        session.rollback()

    def test_there_is_no_update_so_the_recommendation_cannot_be_rewritten(
        self, session
    ) -> None:
        """The single most load-bearing absence in ACT-24 (field 15). §20.6: an
        override "never rewrites ``recommended_level_id``" — and an ``update``
        here is the only way that rewrite could reach the column."""
        assert not hasattr(SqlAlchemyPlacementResultRepository, "update")
        assert not hasattr(SqlAlchemyPlacementResultRepository, "remove")
        assert not hasattr(SqlAlchemyPlacementResultRepository, "delete")

    def test_an_unscoped_repository_refuses_to_write(self, session) -> None:
        result = PlacementResult.record(
            tenant_id=TENANT_A,
            placement_test_id="test-x",
            recommended_level_id=LEVEL_RECOMMENDED,
        )
        with pytest.raises(ValueError):
            SqlAlchemyPlacementResultRepository(session).add(result)


class TestPlacementLevelOverrideRepository:
    def test_an_override_round_trips_every_column(self, session) -> None:
        test = _add_test(session)
        result = _add_result(session, str(test.id))
        override = _add_override(session, str(result.id), reason="parent request")
        [reloaded] = _overrides_repo(session).list_by_result(TENANT_A, str(result.id))
        assert reloaded.id == override.id
        assert reloaded.tenant_id == TENANT_A
        assert reloaded.placement_result_id == str(result.id)
        assert reloaded.overridden_to_level_id == LEVEL_OVERRIDE
        assert reloaded.reason == "parent request"
        assert reloaded.decided_at is not None

    def test_the_recommendation_row_is_untouched_by_an_override(
        self, session
    ) -> None:
        """The acceptance criterion, read straight off the table: after the
        override, ``recommended_level_id`` still holds the recommended level and
        the result's ``version`` has not moved."""
        test = _add_test(session)
        result = _add_result(session, str(test.id))
        before = session.execute(
            select(results_table).where(results_table.c.id == str(result.id))
        ).mappings().one()

        _add_override(session, str(result.id))

        after = session.execute(
            select(results_table).where(results_table.c.id == str(result.id))
        ).mappings().one()
        assert after["recommended_level_id"] == LEVEL_RECOMMENDED
        assert after["recommended_level_id"] == before["recommended_level_id"]
        assert after["version"] == before["version"]
        assert after["updated_at"] == before["updated_at"]

    def test_list_by_result_is_tenant_scoped(self, session) -> None:
        test = _add_test(session)
        result = _add_result(session, str(test.id))
        _add_override(session, str(result.id))
        assert (
            _overrides_repo(session, TENANT_B).list_by_result(
                TENANT_B, str(result.id)
            )
            == []
        )

    def test_the_trail_is_oldest_first_and_unreduced(self, session) -> None:
        """Two overrides both stay visible, in one stable order. No "effective
        level" is computed from the trail — §20.10 item 5 has not ruled that a
        second override is even legitimate, so nothing here picks a winner."""
        test = _add_test(session)
        result = _add_result(session, str(test.id))
        base = datetime.now(UTC)
        first = _add_override(
            session, str(result.id), level="lvl-1", decided_at=base
        )
        second = _add_override(
            session,
            str(result.id),
            level="lvl-2",
            decided_at=base + timedelta(minutes=1),
        )
        trail = _overrides_repo(session).list_by_result(TENANT_A, str(result.id))
        assert [str(o.id) for o in trail] == [str(first.id), str(second.id)]
        assert [o.overridden_to_level_id for o in trail] == ["lvl-1", "lvl-2"]

    def test_no_update_and_no_delete_path_exists(self, session) -> None:
        """§20.6 — "**No UPDATE and no DELETE path may exist at any layer**".
        This is that layer's assertion: the class has exactly one write."""
        assert not hasattr(SqlAlchemyPlacementLevelOverrideRepository, "update")
        assert not hasattr(SqlAlchemyPlacementLevelOverrideRepository, "remove")
        assert not hasattr(SqlAlchemyPlacementLevelOverrideRepository, "delete")

    def test_the_override_table_has_no_version_column(self, session) -> None:
        assert "version" not in overrides_table.c

    def test_an_unscoped_repository_refuses_to_write(self, session) -> None:
        override = PlacementLevelOverride.record(
            tenant_id=TENANT_A,
            placement_result_id="result-x",
            overridden_to_level_id=LEVEL_OVERRIDE,
        )
        with pytest.raises(ValueError):
            SqlAlchemyPlacementLevelOverrideRepository(session).add(override)
