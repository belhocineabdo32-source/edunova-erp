"""ACT-21 - Admission management-decision repository: round-trip, tenant
isolation, ordering and the absence of any write path other than the append.

ADR-033 §19.5 (Amendment A1) ratifies the shape - ``id``, ``tenant_id`` NOT
NULL, ``decision``, ``decided_by``, ``decided_at``, ``rationale`` nullable, and
the demand context the decision answers - and makes five properties structural
rather than incidental. Each gets a test here:

1. **Zero translation.** Ten fields in, ten columns out, nothing renamed and
   nothing normalized (ADR-027).
2. **Tenant isolation.** ``list_by_request`` filters on ``tenant_id`` as well as
   ``admission_request_id``, so a shared request identifier can never leak
   another school's decision history (TI-1 / ID-008A).
3. **Deterministic ordering.** ``decided_at`` asc with ``id`` asc as the
   tie-break, so a superseded decision stays visible *beside* the one that
   replaced it in one stable order.
4. **Append-only.** The class exposes ``add`` and nothing else that writes - no
   ``update``, no ``remove``, no ``delete``. This is what makes "history is
   preserved" (ACT-21 field 12, OD-1 item 5) enforceable instead of a
   convention.
5. **No aggregate read.** There is deliberately no ``list_by_program_level``:
   aggregating decisions across a demand group is the shape of the
   recommendation table §19.8 refuses, and ACT-20 owns demand aggregation.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_management_decision import (
    AdmissionManagementDecision,
)
from app.domains.admission.identifiers import AdmissionManagementDecisionId
from app.domains.admission.value_objects.admission_management_decision_value import (
    AdmissionManagementDecisionValue as Decision,
)
from app.infrastructure.persistence.admission.admission_management_decision_repository import (  # noqa: E501
    SqlAlchemyAdmissionManagementDecisionRepository,
)
from app.infrastructure.persistence.admission.admission_management_decisions_table import (  # noqa: E501
    admission_management_decisions_table as decisions_table,
)

TENANT_A = "school-a"
TENANT_B = "school-b"
REQUEST = "req-1"
PROGRAM = "prog-a"
LEVEL = "lvl-a"


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    decisions_table.create(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


def _repo(session, tenant=TENANT_A):
    return SqlAlchemyAdmissionManagementDecisionRepository(session, tenant_id=tenant)


def _decide(
    session,
    *,
    tenant=TENANT_A,
    request_id=REQUEST,
    decision=Decision.OPEN_GROUP,
    program_id=PROGRAM,
    level_id=LEVEL,
    pending_demand_count=7,
    rationale=None,
    decided_at=None,
    decided_by="user-1",
) -> AdmissionManagementDecision:
    record = AdmissionManagementDecision.record(
        tenant_id=tenant,
        admission_request_id=request_id,
        decision=decision,
        program_id=program_id,
        level_id=level_id,
        pending_demand_count=pending_demand_count,
        rationale=rationale,
        decided_at=decided_at,
        decided_by=decided_by,
    )
    _repo(session, tenant).add(record)
    session.commit()
    return record


class TestManagementDecisionRoundTrip:
    def test_a_decision_round_trips_every_field(self, session) -> None:
        record = _decide(
            session,
            decision=Decision.OPEN_MULTIPLE,
            pending_demand_count=23,
            rationale="two cohorts fit the timetable",
        )
        [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert reloaded.id == record.id
        assert reloaded.tenant_id == TENANT_A
        assert reloaded.admission_request_id == REQUEST
        assert reloaded.decision is Decision.OPEN_MULTIPLE
        assert reloaded.program_id == PROGRAM
        assert reloaded.level_id == LEVEL
        assert reloaded.pending_demand_count == 23
        assert reloaded.rationale == "two cohorts fit the timetable"
        assert reloaded.decided_by == "user-1"
        assert reloaded.decided_at is not None

    def test_decision_comes_back_as_the_enum_not_a_string(self, session) -> None:
        """The mapper re-asserts ``AdmissionManagementDecisionValue`` on the way
        in, so a value written outside the six-member vocabulary cannot be read
        back as if it were legitimate."""
        _decide(session, decision=Decision.SPLIT)
        [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert isinstance(reloaded.decision, Decision)
        assert reloaded.decision.value == "split"

    def test_all_six_ratified_values_round_trip(self, session) -> None:
        """ADR-033:466 - ``open_group`` / ``delay`` / ``reject`` / ``merge`` /
        ``open_multiple`` / ``split``. Every one is storable; none is
        privileged, and none of them executes anything."""
        base = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
        for offset, value in enumerate(Decision):
            _decide(
                session,
                decision=value,
                decided_at=base + timedelta(hours=offset),
            )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [e.decision for e in entries] == list(Decision)

    def test_nullable_fields_may_be_null(self, session) -> None:
        _decide(session, rationale=None, decided_by=None)
        [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert reloaded.rationale is None
        assert reloaded.decided_by is None

    def test_a_zero_pending_count_is_stored_not_treated_as_missing(
        self, session
    ) -> None:
        """Zero is a legitimate snapshot: a decision can be taken against a pool
        that has just emptied. The column is NOT NULL, so zero must round-trip
        rather than being coerced to NULL or rejected."""
        _decide(session, pending_demand_count=0)
        [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert reloaded.pending_demand_count == 0

    def test_get_by_id_is_tenant_scoped(self, session) -> None:
        record = _decide(session)
        assert _repo(session, TENANT_A).get_by_id(record.id) is not None
        assert _repo(session, TENANT_B).get_by_id(record.id) is None
        assert _repo(session, TENANT_A).exists_by_id(record.id) is True
        assert _repo(session, TENANT_B).exists_by_id(record.id) is False

    def test_missing_id_is_none_not_an_error(self, session) -> None:
        assert (
            _repo(session).get_by_id(AdmissionManagementDecisionId("nope")) is None
        )

    def test_rows_persist_verbatim(self, session) -> None:
        """A direct read of the table proves the tenant column is written, the
        decision is stored as its plain string value, and nothing normalizes the
        free-text rationale on the way in (ADR-027)."""
        _decide(
            session,
            decision=Decision.DELAY,
            rationale="wait for the September intake",
            pending_demand_count=4,
        )
        row = session.execute(select(decisions_table)).mappings().one()
        assert row["tenant_id"] == TENANT_A
        assert row["admission_request_id"] == REQUEST
        assert row["decision"] == "delay"
        assert row["rationale"] == "wait for the September intake"
        assert row["program_id"] == PROGRAM
        assert row["level_id"] == LEVEL
        assert row["pending_demand_count"] == 4
        assert row["decided_by"] == "user-1"


class TestManagementDecisionTableShape:
    def test_the_table_has_exactly_the_ratified_columns(self) -> None:
        """§19.5's field set, asserted for equality so an eleventh column fails
        this test. In particular there is no ``recommendation_id``: §19.8
        refuses the table it would point at (plan ACT-21 field 13)."""
        assert set(decisions_table.c.keys()) == {
            "id",
            "tenant_id",
            "admission_request_id",
            "decision",
            "decided_by",
            "decided_at",
            "rationale",
            "program_id",
            "level_id",
            "pending_demand_count",
        }

    def test_table_has_no_version_column(self) -> None:
        """Rows are never updated, so there is no optimistic-lock guard to keep
        (the append-only leaf precedent, ADR-033 §11)."""
        assert "version" not in decisions_table.c

    def test_decision_is_a_varchar_not_a_new_enum_type(self) -> None:
        """§19.5's DDL list authorizes exactly one enum change - extending
        ``admissionstatus``, already spent by ACT-17. A second PostgreSQL enum
        type would be schema vocabulary this act was not granted."""
        from sqlalchemy import Enum as SAEnum
        from sqlalchemy import String

        assert isinstance(decisions_table.c.decision.type, String)
        assert not isinstance(decisions_table.c.decision.type, SAEnum)

    def test_nullability_matches_the_ratified_field_set(self) -> None:
        assert decisions_table.c.tenant_id.nullable is False
        assert decisions_table.c.admission_request_id.nullable is False
        assert decisions_table.c.decision.nullable is False
        assert decisions_table.c.decided_at.nullable is False
        # The demand context is part of the record, not an optional annotation:
        # a decision without its own inputs is not the §19.5 record.
        assert decisions_table.c.program_id.nullable is False
        assert decisions_table.c.level_id.nullable is False
        assert decisions_table.c.pending_demand_count.nullable is False
        # §19.5 makes exactly these two optional.
        assert decisions_table.c.decided_by.nullable is True
        assert decisions_table.c.rationale.nullable is True


class TestManagementDecisionTenantIsolation:
    def test_same_request_id_in_two_tenants_stays_separate(self, session) -> None:
        """The identifier is shared deliberately: isolation must come from the
        tenant filter, not from identifier uniqueness."""
        _decide(session, tenant=TENANT_A, rationale="A secret")
        _decide(session, tenant=TENANT_B, rationale="B secret")
        a = _repo(session, TENANT_A).list_by_request(TENANT_A, REQUEST)
        b = _repo(session, TENANT_B).list_by_request(TENANT_B, REQUEST)
        assert [x.rationale for x in a] == ["A secret"]
        assert [x.rationale for x in b] == ["B secret"]

    def test_foreign_tenant_read_returns_empty(self, session) -> None:
        _decide(session, tenant=TENANT_A)
        assert _repo(session, TENANT_B).list_by_request(TENANT_B, REQUEST) == []

    def test_explicit_tenant_argument_filters_an_unscoped_repository(
        self, session
    ) -> None:
        """``list_by_request`` takes the tenant explicitly, so an unscoped
        repository still cannot read across tenants."""
        _decide(session, tenant=TENANT_A)
        unscoped = SqlAlchemyAdmissionManagementDecisionRepository(session)
        assert len(unscoped.list_by_request(TENANT_A, REQUEST)) == 1
        assert unscoped.list_by_request(TENANT_B, REQUEST) == []

    def test_other_request_in_same_tenant_is_excluded(self, session) -> None:
        _decide(session, request_id="req-1", rationale="first")
        _decide(session, request_id="req-2", rationale="second")
        [only] = _repo(session).list_by_request(TENANT_A, "req-2")
        assert only.rationale == "second"

    def test_unscoped_write_is_refused(self, session) -> None:
        """ADR-028 §9: a write without a tenant scope is a programming error,
        not a silently-untenanted row."""
        record = AdmissionManagementDecision.record(
            tenant_id=TENANT_A,
            admission_request_id=REQUEST,
            decision=Decision.MERGE,
            program_id=PROGRAM,
            level_id=LEVEL,
            pending_demand_count=3,
        )
        unscoped = SqlAlchemyAdmissionManagementDecisionRepository(session)
        with pytest.raises(ValueError, match="add\\(\\) requires a tenant_id"):
            unscoped.add(record)
        assert session.execute(select(decisions_table)).first() is None


class TestManagementDecisionOrdering:
    def test_ordered_by_decided_at_ascending(self, session) -> None:
        base = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
        # Inserted out of order on purpose.
        _decide(session, rationale="third", decided_at=base + timedelta(hours=2))
        _decide(session, rationale="first", decided_at=base)
        _decide(session, rationale="second", decided_at=base + timedelta(hours=1))
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [e.rationale for e in entries] == ["first", "second", "third"]

    def test_identical_timestamps_break_ties_on_id(self, session) -> None:
        """Two decisions recorded in the same second must still have one stable
        order across repeated reads."""
        same = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
        ids = sorted(
            str(_decide(session, rationale=r, decided_at=same).id)
            for r in ("a", "b", "c")
        )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [str(e.id) for e in entries] == ids
        again = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [str(e.id) for e in again] == ids

    def test_empty_history_is_an_empty_list(self, session) -> None:
        assert _repo(session).list_by_request(TENANT_A, "never-decided") == []


class TestManagementDecisionIsAppendOnly:
    def test_repository_exposes_no_update_or_remove(self, session) -> None:
        """§19.5 / ACT-21 field 12: no UPDATE and no DELETE path may exist at
        any layer. Asserted against the class, so adding one later fails."""
        repo = _repo(session)
        for forbidden in ("update", "remove", "delete", "save", "purge"):
            assert not hasattr(repo, forbidden), forbidden

    def test_add_is_the_only_write(self) -> None:
        public = {
            name
            for name in dir(SqlAlchemyAdmissionManagementDecisionRepository)
            if not name.startswith("_")
        }
        assert public == {"add", "get_by_id", "exists_by_id", "list_by_request"}

    def test_there_is_no_cross_request_or_per_program_aggregate_read(self) -> None:
        """§19.8 refuses the recommendation table, and ACT-20 owns demand
        aggregation. A ``list_by_program_level`` here would be that table in
        query form, so its absence is asserted rather than assumed."""
        public = {
            name
            for name in dir(SqlAlchemyAdmissionManagementDecisionRepository)
            if not name.startswith("_")
        }
        for forbidden in (
            "list_by_program_level",
            "list_by_program",
            "list_all",
            "count_by_decision",
            "summarize",
            "aggregate",
        ):
            assert forbidden not in public, forbidden

    def test_a_reversal_appends_rather_than_rewrites(self, session) -> None:
        """ACT-21 field 12: "history is preserved". A management team that
        decides ``DELAY`` and later decides ``OPEN_GROUP`` leaves two rows, and
        the first one still says ``DELAY`` - so the record explains what was
        thought at the time, not only how it ended."""
        base = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
        first = _decide(
            session,
            decision=Decision.DELAY,
            pending_demand_count=4,
            decided_at=base,
        )
        _decide(
            session,
            decision=Decision.OPEN_GROUP,
            pending_demand_count=11,
            decided_at=base + timedelta(days=30),
        )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert len(entries) == 2
        assert entries[0].id == first.id
        assert entries[0].decision is Decision.DELAY
        assert entries[0].pending_demand_count == 4
        assert entries[1].decision is Decision.OPEN_GROUP
        assert entries[1].pending_demand_count == 11

    def test_the_count_snapshot_is_frozen_at_decision_time(self, session) -> None:
        """``pending_demand_count`` is a point-in-time snapshot: nothing
        recomputes it on read, so the stored figure keeps explaining the
        decision after the pool it counted has moved on."""
        record = _decide(session, pending_demand_count=9)
        for _ in range(3):
            [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
            assert reloaded.pending_demand_count == 9
            assert reloaded.id == record.id

    def test_a_decision_is_never_silently_deleted(self, session) -> None:
        """OD-1 item 5 through the repository: there is no call that removes a
        row, so once appended a decision stays readable."""
        record = _decide(session)
        for _ in range(3):
            assert _repo(session).exists_by_id(record.id) is True
        assert len(_repo(session).list_by_request(TENANT_A, REQUEST)) == 1

    def test_add_does_not_commit(self, session) -> None:
        """Commit-free repository: the UoW owns the transaction, so a rolled
        back unit of work leaves no decision row behind."""
        record = AdmissionManagementDecision.record(
            tenant_id=TENANT_A,
            admission_request_id=REQUEST,
            decision=Decision.REJECT,
            program_id=PROGRAM,
            level_id=LEVEL,
            pending_demand_count=1,
        )
        _repo(session).add(record)
        session.rollback()
        assert _repo(session).list_by_request(TENANT_A, REQUEST) == []


class TestManagementDecisionGuards:
    def test_rationale_at_the_limit_is_stored(self, session) -> None:
        _decide(session, rationale="r" * 500)
        [entry] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert len(entry.rationale) == 500

    def test_overlong_rationale_never_reaches_the_table(self, session) -> None:
        from app.domains.admission.exceptions import (
            InvalidAdmissionConfigurationError,
        )

        with pytest.raises(InvalidAdmissionConfigurationError):
            _decide(session, rationale="r" * 501)
        assert _repo(session).list_by_request(TENANT_A, REQUEST) == []

    def test_a_raw_string_decision_is_refused(self, session) -> None:
        """A plain string would silently widen the six-value vocabulary §19.6
        keeps closed, so the entity refuses it at the boundary."""
        from app.domains.admission.exceptions import (
            InvalidAdmissionConfigurationError,
        )

        with pytest.raises(InvalidAdmissionConfigurationError):
            _decide(session, decision="open_group")
        with pytest.raises(InvalidAdmissionConfigurationError):
            _decide(session, decision="approve")
        assert _repo(session).list_by_request(TENANT_A, REQUEST) == []

    def test_demand_context_is_required(self, session) -> None:
        from app.domains.admission.exceptions import (
            InvalidAdmissionConfigurationError,
        )

        with pytest.raises(InvalidAdmissionConfigurationError):
            _decide(session, program_id="")
        with pytest.raises(InvalidAdmissionConfigurationError):
            _decide(session, level_id="   ")
        with pytest.raises(InvalidAdmissionConfigurationError):
            _decide(session, pending_demand_count=-1)
        assert _repo(session).list_by_request(TENANT_A, REQUEST) == []
