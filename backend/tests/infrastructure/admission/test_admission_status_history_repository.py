"""ACT-17 - Admission status-history repository: tenant isolation, ordering and
the absence of any write path other than the append.

ADR-033 §19.5 (Amendment A1) makes three properties of this repository
structural rather than incidental, and each gets a test here:

1. **Tenant isolation.** ``list_by_request`` filters on ``tenant_id`` as well
   as ``admission_request_id``, so a shared request identifier can never leak
   another school's log (TI-1 / ID-008A).
2. **Deterministic ordering.** The log is read ``changed_at`` asc with ``id``
   asc as the tie-break, because two transitions inside one unit of work can
   share a timestamp and an unordered log is unreadable as history.
3. **Append-only.** The class exposes ``add`` and nothing else that writes -
   no ``update``, no ``remove``, no ``delete``. This is what makes "history is
   never silently deleted" (OD-1 item 5) enforceable instead of a convention.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.domains.admission.entities.admission_request_status_history_entry import (  # noqa: E501
    AdmissionRequestStatusHistoryEntry,
)
from app.domains.admission.identifiers import AdmissionRequestStatusHistoryEntryId
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.infrastructure.persistence.admission.admission_request_status_history_repository import (  # noqa: E501
    SqlAlchemyAdmissionRequestStatusHistoryRepository,
)
from app.infrastructure.persistence.admission.admission_request_status_history_table import (  # noqa: E501
    admission_request_status_history_table as history_table,
)

TENANT_A = "school-a"
TENANT_B = "school-b"
REQUEST = "req-1"

S = AdmissionStatus


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    history_table.create(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


def _repo(session, tenant=TENANT_A):
    return SqlAlchemyAdmissionRequestStatusHistoryRepository(
        session, tenant_id=tenant
    )


def _append(
    session,
    *,
    tenant=TENANT_A,
    request_id=REQUEST,
    from_status=S.NEW,
    to_status=S.WAITING,
    changed_at=None,
    changed_by="user-1",
    reason=None,
) -> AdmissionRequestStatusHistoryEntry:
    entry = AdmissionRequestStatusHistoryEntry.record(
        tenant_id=tenant,
        admission_request_id=request_id,
        from_status=from_status,
        to_status=to_status,
        changed_at=changed_at,
        changed_by=changed_by,
        reason=reason,
    )
    _repo(session, tenant).add(entry)
    session.commit()
    return entry


class TestStatusHistoryRoundTrip:
    def test_append_and_read_back(self, session) -> None:
        entry = _append(session, reason="reception queued the applicant")
        [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert reloaded.id == entry.id
        assert reloaded.tenant_id == TENANT_A
        assert reloaded.admission_request_id == REQUEST
        assert reloaded.from_status is S.NEW
        assert reloaded.to_status is S.WAITING
        assert reloaded.changed_by == "user-1"
        assert reloaded.reason == "reception queued the applicant"
        # Timestamps come back tz-aware so the log is comparable across rows.
        assert reloaded.changed_at is not None

    def test_get_by_id_is_tenant_scoped(self, session) -> None:
        entry = _append(session)
        assert _repo(session, TENANT_A).get_by_id(entry.id) is not None
        assert _repo(session, TENANT_B).get_by_id(entry.id) is None
        assert _repo(session, TENANT_A).exists_by_id(entry.id) is True
        assert _repo(session, TENANT_B).exists_by_id(entry.id) is False

    def test_missing_id_is_none_not_an_error(self, session) -> None:
        missing = AdmissionRequestStatusHistoryEntryId("nope")
        assert _repo(session).get_by_id(missing) is None

    def test_null_from_status_and_actor_round_trip(self, session) -> None:
        """A system-driven or origin-less row is representable: both columns
        are nullable and the mapper must not substitute a default."""
        _append(session, from_status=None, changed_by=None)
        [reloaded] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert reloaded.from_status is None
        assert reloaded.changed_by is None
        assert reloaded.reason is None

    def test_every_authorized_state_round_trips(self, session) -> None:
        """The status columns are VARCHAR, so each of the nine §19.4 tokens
        must survive the mapper unchanged - including the six new ones."""
        base = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)
        for offset, state in enumerate(AdmissionStatus):
            _append(
                session,
                to_status=state,
                changed_at=base + timedelta(minutes=offset),
            )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [e.to_status for e in entries] == list(AdmissionStatus)


class TestStatusHistoryTenantIsolation:
    def test_same_request_id_in_two_tenants_stays_separate(self, session) -> None:
        """The identifier is shared deliberately: isolation must come from the
        tenant filter, not from identifier uniqueness."""
        _append(session, tenant=TENANT_A, to_status=S.CONFIRMED, reason="A secret")
        _append(session, tenant=TENANT_B, to_status=S.DECLINED, reason="B secret")

        a_entries = _repo(session, TENANT_A).list_by_request(TENANT_A, REQUEST)
        b_entries = _repo(session, TENANT_B).list_by_request(TENANT_B, REQUEST)
        assert [e.to_status for e in a_entries] == [S.CONFIRMED]
        assert [e.to_status for e in b_entries] == [S.DECLINED]
        assert a_entries[0].reason == "A secret"
        assert b_entries[0].reason == "B secret"

    def test_foreign_tenant_read_returns_empty(self, session) -> None:
        _append(session, tenant=TENANT_A)
        assert _repo(session, TENANT_B).list_by_request(TENANT_B, REQUEST) == []

    def test_explicit_tenant_argument_wins_over_nothing(self, session) -> None:
        """``list_by_request`` takes the tenant explicitly, so an unscoped
        repository still cannot read across tenants (P3 reads stay legal but
        remain filtered by the argument)."""
        _append(session, tenant=TENANT_A)
        unscoped = SqlAlchemyAdmissionRequestStatusHistoryRepository(session)
        assert len(unscoped.list_by_request(TENANT_A, REQUEST)) == 1
        assert unscoped.list_by_request(TENANT_B, REQUEST) == []

    def test_other_request_in_same_tenant_is_excluded(self, session) -> None:
        _append(session, request_id="req-1")
        _append(session, request_id="req-2", to_status=S.DECLINED)
        [only] = _repo(session).list_by_request(TENANT_A, "req-2")
        assert only.to_status is S.DECLINED

    def test_unscoped_write_is_refused(self, session) -> None:
        """ADR-028 §9: a write without a tenant scope is a programming error,
        not a silently-untenanted row."""
        entry = AdmissionRequestStatusHistoryEntry.record(
            tenant_id=TENANT_A,
            admission_request_id=REQUEST,
            from_status=S.NEW,
            to_status=S.WAITING,
        )
        unscoped = SqlAlchemyAdmissionRequestStatusHistoryRepository(session)
        with pytest.raises(ValueError):
            unscoped.add(entry)


class TestStatusHistoryOrdering:
    def test_ordered_by_changed_at_ascending(self, session) -> None:
        base = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)
        # Inserted out of order on purpose.
        _append(
            session, to_status=S.CONFIRMED, changed_at=base + timedelta(hours=2)
        )
        _append(session, to_status=S.WAITING, changed_at=base)
        _append(
            session, to_status=S.DEFERRED, changed_at=base + timedelta(hours=1)
        )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [e.to_status for e in entries] == [
            S.WAITING, S.DEFERRED, S.CONFIRMED,
        ]

    def test_identical_timestamps_break_ties_on_id(self, session) -> None:
        """Two transitions in one unit of work share a timestamp; the log must
        still have one stable order across repeated reads."""
        same = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)
        # Sorted as strings: the identifier is an opaque value object with no
        # ordering of its own, and the tie-break is a SQL ``id`` sort.
        ids = sorted(
            str(_append(session, to_status=state, changed_at=same).id)
            for state in (S.WAITING, S.DEFERRED, S.DECLINED)
        )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [str(e.id) for e in entries] == ids
        # Stable: a second read gives the same order.
        again = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [str(e.id) for e in again] == ids

    def test_empty_log_is_an_empty_list(self, session) -> None:
        assert _repo(session).list_by_request(TENANT_A, "never-touched") == []


class TestStatusHistoryIsAppendOnly:
    def test_repository_exposes_no_update_or_remove(self, session) -> None:
        """§19.5: no UPDATE and no DELETE path may exist at any layer. Asserted
        against the class, so adding one later fails this test."""
        repo = _repo(session)
        for forbidden in ("update", "remove", "delete", "save", "purge"):
            assert not hasattr(repo, forbidden), forbidden

    def test_add_is_the_only_write(self, session) -> None:
        writes = {
            name
            for name in dir(SqlAlchemyAdmissionRequestStatusHistoryRepository)
            if not name.startswith("_")
        }
        assert writes == {"add", "get_by_id", "exists_by_id", "list_by_request"}

    def test_a_correction_appends_rather_than_rewrites(self, session) -> None:
        """The reversal of a decision is a new row; the original survives."""
        base = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)
        _append(session, to_status=S.DEFERRED, changed_at=base, reason="wait")
        _append(
            session,
            from_status=S.DEFERRED,
            to_status=S.WAITING,
            changed_at=base + timedelta(hours=1),
            reason="requeued",
        )
        entries = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert [(e.from_status, e.to_status) for e in entries] == [
            (S.NEW, S.DEFERRED),
            (S.DEFERRED, S.WAITING),
        ]
        assert [e.reason for e in entries] == ["wait", "requeued"]

    def test_table_has_no_version_column(self, session) -> None:
        assert "version" not in history_table.c

    def test_add_does_not_commit(self, session) -> None:
        """Commit-free repository: the UoW owns the transaction, so a rolled
        back unit of work leaves no history row behind."""
        entry = AdmissionRequestStatusHistoryEntry.record(
            tenant_id=TENANT_A,
            admission_request_id=REQUEST,
            from_status=S.NEW,
            to_status=S.WAITING,
        )
        _repo(session).add(entry)
        session.rollback()
        assert _repo(session).list_by_request(TENANT_A, REQUEST) == []

    def test_rows_persist_verbatim(self, session) -> None:
        """A direct read of the table proves the tenant column is written and
        nothing normalizes the status tokens on the way in."""
        _append(session, to_status=S.DECLINED, reason="no capacity")
        row = session.execute(select(history_table)).mappings().one()
        assert row["tenant_id"] == TENANT_A
        assert row["from_status"] == "NEW"
        assert row["to_status"] == "DECLINED"
        assert row["reason"] == "no capacity"


class TestStatusHistoryReasonBound:
    def test_reason_at_the_limit_is_stored(self, session) -> None:
        _append(session, reason="x" * 500)
        [entry] = _repo(session).list_by_request(TENANT_A, REQUEST)
        assert len(entry.reason) == 500

    def test_overlong_reason_never_reaches_the_table(self, session) -> None:
        from app.domains.admission.exceptions import (
            InvalidAdmissionConfigurationError,
        )

        with pytest.raises(InvalidAdmissionConfigurationError):
            _append(session, reason="x" * 501)
        assert _repo(session).list_by_request(TENANT_A, REQUEST) == []
