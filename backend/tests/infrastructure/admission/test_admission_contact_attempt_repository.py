"""ACT-18 - Admission contact-attempt repository: round-trip, tenant isolation,
ordering and the absence of any write path other than the append.

ADR-033:465 ratifies the shape - "Field set is BR-105 and BR-109 exactly:
``id``, ``tenant_id`` NOT NULL, ``admission_request_id`` FK NOT NULL,
``attempted_at``, ``attempted_by``, ``result``, ``notes``,
``next_follow_up_date`` nullable. Append-only. No field beyond BR-105/109 may
be invented" - and §19.5 makes four properties structural rather than
incidental. Each gets a test here:

1. **Zero translation.** Eight fields in, eight columns out, nothing renamed
   and nothing normalized (ADR-027).
2. **Tenant isolation.** ``list_by_request`` filters on ``tenant_id`` as well
   as ``admission_request_id``, so a shared request identifier can never leak
   another school's contact history (TI-1 / ID-008A).
3. **Deterministic ordering.** ``attempted_at`` asc with ``id`` asc as the
   tie-break, because two attempts appended in one unit of work can share a
   timestamp and an unordered history is unreadable.
4. **Append-only.** The class exposes ``add`` and nothing else that writes -
   no ``update``, no ``remove``, no ``delete``. This is what makes "an attempt
   is never silently deleted" (ACT-18 field 11, OD-1 item 5) enforceable
   instead of a convention.
"""
from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_contact_attempt import (
    AdmissionContactAttempt,
)
from app.domains.admission.identifiers import AdmissionContactAttemptId
from app.infrastructure.persistence.admission.admission_contact_attempt_repository import (  # noqa: E501
    SqlAlchemyAdmissionContactAttemptRepository,
)
from app.infrastructure.persistence.admission.admission_contact_attempts_table import (  # noqa: E501
    admission_contact_attempts_table as attempts_table,
)

TENANT_A = "school-a"
TENANT_B = "school-b"
REQUEST = "req-1"
FOLLOW_UP = date(2026, 9, 1)


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    attempts_table.create(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


def _repo(session, tenant=TENANT_A):
    return SqlAlchemyAdmissionContactAttemptRepository(session, tenant_id=tenant)


def _schedule(
    session,
    *,
    tenant=TENANT_A,
    request_id=REQUEST,
    next_follow_up_date=FOLLOW_UP,
    notes=None,
    attempted_at=None,
    attempted_by="user-1",
) -> AdmissionContactAttempt:
    attempt = AdmissionContactAttempt.schedule(
        tenant_id=tenant,
        admission_request_id=request_id,
        next_follow_up_date=next_follow_up_date,
        notes=notes,
        attempted_at=attempted_at,
        attempted_by=attempted_by,
    )
    _repo(session, tenant).add(attempt)
    session.commit()
    return attempt


def _record(
    session,
    *,
    tenant=TENANT_A,
    request_id=REQUEST,
    result="no answer",
    notes=None,
    next_follow_up_date=None,
    attempted_at=None,
    attempted_by="user-1",
) -> AdmissionContactAttempt:
    attempt = AdmissionContactAttempt.record(
        tenant_id=tenant,
        admission_request_id=request_id,
        result=result,
        notes=notes,
        next_follow_up_date=next_follow_up_date,
        attempted_at=attempted_at,
        attempted_by=attempted_by,
    )
    _repo(session, tenant).add(attempt)
    session.commit()
    return attempt


class TestContactAttemptRoundTrip:
    def test_a_recorded_attempt_round_trips_every_field(self, session) -> None:
        attempt = _record(
            session,
            result="reached, interested",
            notes="wants a tour on Saturday",
            next_follow_up_date=FOLLOW_UP,
        )
        [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert reloaded.id == attempt.id
        assert reloaded.tenant_id == TENANT_A
        assert reloaded.admission_request_id == REQUEST
        assert reloaded.result == "reached, interested"
        assert reloaded.notes == "wants a tour on Saturday"
        assert reloaded.next_follow_up_date == FOLLOW_UP
        assert reloaded.attempted_by == "user-1"
        assert reloaded.attempted_at is not None

    def test_a_scheduled_attempt_round_trips_with_a_null_result(
        self, session
    ) -> None:
        """§19.4: scheduling "creates the attempt record" before the contact
        happens, so ``result`` is legitimately NULL and the mapper must not
        substitute a placeholder."""
        _schedule(session, notes="left a voicemail")
        [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert reloaded.result is None
        assert reloaded.next_follow_up_date == FOLLOW_UP
        assert reloaded.notes == "left a voicemail"

    def test_all_nullable_fields_may_be_null(self, session) -> None:
        _record(
            session, notes=None, next_follow_up_date=None, attempted_by=None,
        )
        [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert reloaded.notes is None
        assert reloaded.next_follow_up_date is None
        assert reloaded.attempted_by is None

    def test_get_by_id_is_tenant_scoped(self, session) -> None:
        attempt = _record(session)
        assert _repo(session, TENANT_A).get_by_id(attempt.id) is not None
        assert _repo(session, TENANT_B).get_by_id(attempt.id) is None
        assert _repo(session, TENANT_A).exists_by_id(attempt.id) is True
        assert _repo(session, TENANT_B).exists_by_id(attempt.id) is False

    def test_missing_id_is_none_not_an_error(self, session) -> None:
        assert _repo(session).get_by_id(AdmissionContactAttemptId("nope")) is None

    def test_rows_persist_verbatim(self, session) -> None:
        """A direct read of the table proves the tenant column is written and
        nothing normalizes the free-text fields on the way in (ADR-027)."""
        _record(
            session,
            result="no answer - wrong number",
            notes="the mother did not pick up",
            next_follow_up_date=FOLLOW_UP,
        )
        row = session.execute(select(attempts_table)).mappings().one()
        assert row["tenant_id"] == TENANT_A
        assert row["admission_request_id"] == REQUEST
        assert row["result"] == "no answer - wrong number"
        assert row["notes"] == "the mother did not pick up"
        assert row["attempted_by"] == "user-1"


class TestContactAttemptTableShape:
    def test_the_table_has_exactly_the_br_105_columns(self) -> None:
        """ADR-033:465 - "No field beyond BR-105/109 may be invented".
        Asserted against the table, so a ninth column fails this test."""
        assert set(attempts_table.c.keys()) == {
            "id",
            "tenant_id",
            "admission_request_id",
            "attempted_at",
            "attempted_by",
            "result",
            "notes",
            "next_follow_up_date",
        }

    def test_table_has_no_version_column(self) -> None:
        """Rows are never updated, so there is no optimistic-lock guard to
        keep (the append-only leaf precedent set by ACT-17)."""
        assert "version" not in attempts_table.c

    def test_nullability_matches_the_ratified_field_set(self) -> None:
        assert attempts_table.c.tenant_id.nullable is False
        assert attempts_table.c.admission_request_id.nullable is False
        assert attempts_table.c.attempted_at.nullable is False
        # A scheduled attempt has no result yet, and BR-105's payload columns
        # are optional per ADR-033:465.
        assert attempts_table.c.result.nullable is True
        assert attempts_table.c.notes.nullable is True
        assert attempts_table.c.next_follow_up_date.nullable is True
        assert attempts_table.c.attempted_by.nullable is True


class TestContactAttemptTenantIsolation:
    def test_same_request_id_in_two_tenants_stays_separate(self, session) -> None:
        """The identifier is shared deliberately: isolation must come from the
        tenant filter, not from identifier uniqueness."""
        _record(session, tenant=TENANT_A, result="A secret")
        _record(session, tenant=TENANT_B, result="B secret")
        a = _repo(session, TENANT_A).list_by_request(TENANT_A, REQUEST)
        b = _repo(session, TENANT_B).list_by_request(TENANT_B, REQUEST)
        assert [x.result for x in a] == ["A secret"]
        assert [x.result for x in b] == ["B secret"]

    def test_foreign_tenant_read_returns_empty(self, session) -> None:
        _record(session, tenant=TENANT_A)
        assert _repo(session, TENANT_B).list_by_request(TENANT_B, REQUEST) == []

    def test_explicit_tenant_argument_filters_an_unscoped_repository(
        self, session
    ) -> None:
        """``list_by_request`` takes the tenant explicitly, so an unscoped
        repository still cannot read across tenants (P3 reads stay legal but
        remain filtered by the argument)."""
        _record(session, tenant=TENANT_A)
        unscoped = SqlAlchemyAdmissionContactAttemptRepository(session)
        assert len(unscoped.list_by_request(TENANT_A, REQUEST)) == 1
        assert unscoped.list_by_request(TENANT_B, REQUEST) == []

    def test_other_request_in_same_tenant_is_excluded(self, session) -> None:
        _record(session, request_id="req-1", result="first")
        _record(session, request_id="req-2", result="second")
        [only] = _repo(session).list_by_request(TENANT_A, "req-2")
        assert only.result == "second"

    def test_unscoped_write_is_refused(self, session) -> None:
        """ADR-028 §9: a write without a tenant scope is a programming error,
        not a silently-untenanted row."""
        attempt = AdmissionContactAttempt.record(
            tenant_id=TENANT_A,
            admission_request_id=REQUEST,
            result="no answer",
        )
        unscoped = SqlAlchemyAdmissionContactAttemptRepository(session)
        with pytest.raises(ValueError, match="add\\(\\) requires a tenant_id"):
            unscoped.add(attempt)
        assert session.execute(select(attempts_table)).first() is None


class TestContactAttemptOrdering:
    def test_ordered_by_attempted_at_ascending(self, session) -> None:
        base = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)
        # Inserted out of order on purpose.
        _record(session, result="third", attempted_at=base + timedelta(hours=2))
        _record(session, result="first", attempted_at=base)
        _record(session, result="second", attempted_at=base + timedelta(hours=1))
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [e.result for e in entries] == ["first", "second", "third"]

    def test_identical_timestamps_break_ties_on_id(self, session) -> None:
        """Two attempts appended in one unit of work share a timestamp; the
        history must still have one stable order across repeated reads."""
        same = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)
        ids = sorted(
            str(_record(session, result=r, attempted_at=same).id)
            for r in ("a", "b", "c")
        )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [str(e.id) for e in entries] == ids
        again = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [str(e.id) for e in again] == ids

    def test_empty_history_is_an_empty_list(self, session) -> None:
        assert _repo(session).list_by_request(TENANT_A, "never-contacted") == []

    def test_br_109_many_attempts_on_one_request(self, session) -> None:
        """BR-109 - "a person may be contacted multiple times": the log holds
        every pass, and a scheduled row interleaves with recorded ones."""
        base = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)
        _schedule(session, attempted_at=base)
        _record(session, result="no answer", attempted_at=base + timedelta(days=1))
        _schedule(
            session,
            next_follow_up_date=date(2026, 9, 8),
            attempted_at=base + timedelta(days=2),
        )
        _record(
            session, result="reached at last", attempted_at=base + timedelta(days=3)
        )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [e.result for e in entries] == [
            None, "no answer", None, "reached at last",
        ]
        assert [e.next_follow_up_date for e in entries] == [
            FOLLOW_UP, None, date(2026, 9, 8), None,
        ]
        assert len({str(e.id) for e in entries}) == 4


class TestContactAttemptIsAppendOnly:
    def test_repository_exposes_no_update_or_remove(self, session) -> None:
        """§19.5 / ACT-18 field 11: no UPDATE and no DELETE path may exist at
        any layer. Asserted against the class, so adding one later fails."""
        repo = _repo(session)
        for forbidden in ("update", "remove", "delete", "save", "purge"):
            assert not hasattr(repo, forbidden), forbidden

    def test_add_is_the_only_write(self) -> None:
        public = {
            name
            for name in dir(SqlAlchemyAdmissionContactAttemptRepository)
            if not name.startswith("_")
        }
        assert public == {"add", "get_by_id", "exists_by_id", "list_by_request"}

    def test_a_changed_follow_up_date_appends_rather_than_rewrites(
        self, session
    ) -> None:
        """§19.5: the attempt is the source of truth and is "never the place a
        correction is made - a changed follow-up date is a new attempt, because
        the history is append-only". The original row survives verbatim."""
        base = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)
        first = _schedule(session, attempted_at=base)
        _schedule(
            session,
            next_follow_up_date=date(2026, 9, 8),
            attempted_at=base + timedelta(days=1),
        )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert len(entries) == 2
        assert entries[0].id == first.id
        assert entries[0].next_follow_up_date == FOLLOW_UP
        assert entries[1].next_follow_up_date == date(2026, 9, 8)

    def test_an_attempt_is_never_silently_deleted(self, session) -> None:
        """OD-1 item 5 through the repository: there is no call that removes a
        row, so once appended an attempt stays readable."""
        attempt = _record(session, result="no answer")
        for _ in range(3):
            assert _repo(session).exists_by_id(attempt.id) is True
        assert len(_repo(session).list_by_request(TENANT_A, REQUEST)) == 1

    def test_add_does_not_commit(self, session) -> None:
        """Commit-free repository: the UoW owns the transaction, so a rolled
        back unit of work leaves no attempt row behind."""
        attempt = AdmissionContactAttempt.record(
            tenant_id=TENANT_A,
            admission_request_id=REQUEST,
            result="no answer",
        )
        _repo(session).add(attempt)
        session.rollback()
        assert _repo(session).list_by_request(TENANT_A, REQUEST) == []


class TestContactAttemptBounds:
    def test_fields_at_the_limit_are_stored(self, session) -> None:
        _record(session, result="r" * 500, notes="n" * 2000)
        [entry] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert len(entry.result) == 500
        assert len(entry.notes) == 2000

    def test_overlong_values_never_reach_the_table(self, session) -> None:
        from app.domains.admission.exceptions import (
            InvalidAdmissionConfigurationError,
        )

        with pytest.raises(InvalidAdmissionConfigurationError):
            _record(session, result="r" * 501)
        with pytest.raises(InvalidAdmissionConfigurationError):
            _record(session, notes="n" * 2001)
        assert _repo(session).list_by_request(TENANT_A, REQUEST) == []
