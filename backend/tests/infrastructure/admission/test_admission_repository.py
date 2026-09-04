"""BCMP-006 (Admission BC) — infrastructure repository tests (ADR-033
§6/§11, ADR-028 P3/P4, ADR-027).

Covers: add/get/list roundtrip with zero-translation (tenant_id written
verbatim; status as ``admissionstatus`` name-token), mapper restores
version + base_version (P4), tenant-scoped reads (unscoped get refused /
cross-tenant invisible), unscoped writes refused (P3), version-guarded
UPDATE -> ConflictError (P4) with success-path base-version advance, the
ADR-033 §5.5 delete guard (request referenced by notes -> ConflictError;
note leaf delete works; unreferenced request delete works), note ordering,
and commit-free behavior (no repository-level commit).
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import text

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.identifiers import AdmissionNoteId, AdmissionRequestId
from app.domains.admission.value_objects import AdmissionStatus, Applicant
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.admission.admission_note_repository import (
    SqlAlchemyAdmissionNoteRepository,
)
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)


def _applicant(**kw) -> Applicant:
    defaults = {"first_name": "Ada", "last_name": "Lovelace"}
    defaults.update(kw)
    return Applicant(**defaults)


def _request(**kw) -> AdmissionRequest:
    defaults = {
        "tenant_id": "school-1",
        "applicant": _applicant(),
        "program_id": "prog-1",
        "level_id": "lvl-1",
    }
    defaults.update(kw)
    return AdmissionRequest.create(**defaults)


def _note(request_id: str, **kw):
    from app.domains.admission.entities.admission_note import AdmissionNote

    defaults = {
        "tenant_id": "school-1",
        "admission_request_id": request_id,
        "content": "Follow up",
    }
    defaults.update(kw)
    return AdmissionNote.create(**defaults)


class TestAdmissionRequestRepository:
    def test_add_and_get_by_id_roundtrip(self, session, request_repo) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        loaded = request_repo.get_by_id(r.id)
        assert loaded is not None
        assert loaded.tenant_id == "school-1"
        assert loaded.applicant.first_name == "Ada"
        assert loaded.applicant.last_name == "Lovelace"
        assert loaded.program_id == "prog-1"
        assert loaded.level_id == "lvl-1"
        assert loaded.status is AdmissionStatus.NEW
        assert loaded.student_id is None

    def test_zero_translation_tenant_id_written_verbatim(
        self, session, request_repo,
    ) -> None:
        request_repo.add(_request())
        session.commit()
        row = session.execute(
            text(
                "SELECT tenant_id, first_name, last_name, status, version "
                "FROM admission_requests WHERE tenant_id = 'school-1'"
            )
        ).first()
        assert row is not None
        assert row.tenant_id == "school-1"
        assert row.status == "NEW"
        assert row.version == 1

    def test_mapper_restores_version_and_base_version(
        self, session, request_repo,
    ) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        loaded = request_repo.get_by_id(r.id)
        assert loaded is not None
        assert loaded.version == 1
        assert loaded._base_version == 1  # both restored (P4)

    def test_get_by_id_returns_none_when_not_found(self, request_repo) -> None:
        assert request_repo.get_by_id(AdmissionRequestId("nope")) is None

    def test_exists_by_id(self, session, request_repo) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        assert request_repo.exists_by_id(r.id) is True
        assert request_repo.exists_by_id(AdmissionRequestId("nope")) is False

    def test_get_by_id_is_tenant_scoped(self, session, request_repo) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        other = SqlAlchemyAdmissionRequestRepository(
            session, tenant_id="school-2"
        )
        assert other.get_by_id(r.id) is None
        assert other.exists_by_id(r.id) is False

    def test_unscoped_writes_refused(self, session) -> None:
        unscoped = SqlAlchemyAdmissionRequestRepository(session)
        with pytest.raises(ValueError):
            unscoped.add(_request())
        with pytest.raises(ValueError):
            unscoped.update(_request())
        with pytest.raises(ValueError):
            unscoped.remove(_request())

    def test_update_version_guard_conflict(self, session, request_repo) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        loaded = request_repo.get_by_id(r.id)
        assert loaded is not None
        # simulate concurrent modification: bump the row behind its back
        session.execute(
            text(
                "UPDATE admission_requests SET version = 99 "
                "WHERE id = :id"
            ),
            {"id": str(r.id)},
        )
        session.commit()
        loaded.cancel()
        with pytest.raises(ConflictError):
            request_repo.update(loaded)
        session.rollback()

    def test_update_success_advances_base_version(
        self, session, request_repo,
    ) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        loaded = request_repo.get_by_id(r.id)
        assert loaded is not None
        loaded.cancel()
        assert loaded.status is AdmissionStatus.CANCELLED
        request_repo.update(loaded)
        session.commit()
        assert loaded._base_version == 2
        reloaded = request_repo.get_by_id(r.id)
        assert reloaded is not None
        assert reloaded.status is AdmissionStatus.CANCELLED
        assert reloaded.version == 2

    def test_list_by_tenant_orders_created_at_desc(
        self, session, request_repo,
    ) -> None:
        first = _request()
        request_repo.add(first)
        session.commit()
        second = _request()
        request_repo.add(second)
        session.commit()
        rows = request_repo.list_by_tenant("school-1")
        assert [str(r.id) for r in rows] == [str(second.id), str(first.id)]

    def test_remove_unreferenced_request(self, session, request_repo) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        request_repo.remove(r)
        session.commit()
        assert request_repo.get_by_id(r.id) is None

    def test_remove_guarded_when_referenced_by_notes(
        self, session, request_repo, note_repo,
    ) -> None:
        """ADR-033 §5.5 delete guard — request referenced by notes ->
        ConflictError (409), never a cascade."""
        r = _request()
        request_repo.add(r)
        session.commit()
        note = _note(str(r.id))
        note_repo.add(note)
        session.commit()
        with pytest.raises(ConflictError):
            request_repo.remove(r)
        session.rollback()
        assert request_repo.get_by_id(r.id) is not None


DUE = date(2026, 9, 1)


class TestFollowUpDateProjectionPersistence:
    """ACT-19 — ``admission_requests.next_follow_up_date`` and the reception
    follow-up queue (ADR-033 §19.5, migration ``c3d4e5f6a9b1``).

    The column is a stored projection of the latest contact attempt, so these
    tests are about the two things persistence owns: that the value survives
    the mapper verbatim in both directions, and that
    ``list_by_follow_up_date`` is the indexed equality the reception cockpit
    needs — not an aggregate over the append-only attempt history, and not the
    "due or overdue" range §19.6 keeps forbidden."""

    def _at(self, day: date | None, *, tenant: str = "school-1", **kw):
        r = _request(tenant_id=tenant, **kw)
        if day is not None:
            r.schedule_contact(next_follow_up_date=day)
        return r

    def test_the_projection_round_trips_verbatim(self, session, request_repo) -> None:
        r = self._at(DUE)
        request_repo.add(r)
        session.commit()
        loaded = request_repo.get_by_id(r.id)
        assert loaded is not None
        assert loaded.next_follow_up_date == DUE
        # Zero translation (ADR-027): the date is stored as itself.
        row = session.execute(
            text(
                "SELECT next_follow_up_date FROM admission_requests "
                "WHERE id = :id"
            ),
            {"id": str(r.id)},
        ).first()
        assert row is not None
        assert str(row.next_follow_up_date).startswith("2026-09-01")

    def test_a_request_without_a_follow_up_stores_null(
        self, session, request_repo,
    ) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        assert request_repo.get_by_id(r.id).next_follow_up_date is None
        row = session.execute(
            text(
                "SELECT next_follow_up_date FROM admission_requests "
                "WHERE id = :id"
            ),
            {"id": str(r.id)},
        ).first()
        assert row.next_follow_up_date is None

    def test_clearing_the_projection_persists_as_null(
        self, session, request_repo,
    ) -> None:
        """A concluding ``record_contact`` leaves nothing open, and the UPDATE
        must write NULL rather than leave yesterday's date behind — otherwise
        the request would linger in the queue forever."""
        r = self._at(DUE)
        request_repo.add(r)
        session.commit()
        loaded = request_repo.get_by_id(r.id)
        loaded.record_contact(result="confirmed, no callback needed")
        request_repo.update(loaded)
        session.commit()
        assert request_repo.get_by_id(r.id).next_follow_up_date is None
        assert request_repo.list_by_follow_up_date("school-1", DUE) == []

    def test_list_by_follow_up_date_returns_that_days_requests(
        self, session, request_repo,
    ) -> None:
        due = self._at(DUE)
        request_repo.add(due)
        session.commit()
        rows = request_repo.list_by_follow_up_date("school-1", DUE)
        assert [str(x.id) for x in rows] == [str(due.id)]
        assert rows[0].next_follow_up_date == DUE

    def test_a_null_follow_up_never_matches(self, session, request_repo) -> None:
        """Field 12 — "a request with no follow-up date is absent rather than
        defaulted into the queue". SQL NULL never satisfies an equality, so
        legacy and never-contacted rows are structurally excluded."""
        request_repo.add(_request())
        request_repo.add(self._at(DUE))
        session.commit()
        assert len(request_repo.list_by_follow_up_date("school-1", DUE)) == 1

    def test_it_is_an_equality_not_a_due_or_overdue_range(
        self, session, request_repo,
    ) -> None:
        """Deliberately not ``<=``: "due on or before" IS the overdue concept,
        and overdue is Operations Center vocabulary §19.6 keeps forbidden
        (plan ACT-19 field 14). Yesterday's unanswered follow-up does not
        silently join today's call list — asking for a day returns that day."""
        yesterday = self._at(date(2026, 8, 31))
        today = self._at(DUE)
        tomorrow = self._at(date(2026, 9, 2))
        for r in (yesterday, today, tomorrow):
            request_repo.add(r)
        session.commit()

        assert [str(x.id) for x in request_repo.list_by_follow_up_date(
            "school-1", DUE
        )] == [str(today.id)]
        assert [str(x.id) for x in request_repo.list_by_follow_up_date(
            "school-1", date(2026, 8, 31)
        )] == [str(yesterday.id)]
        assert [str(x.id) for x in request_repo.list_by_follow_up_date(
            "school-1", date(2026, 9, 2)
        )] == [str(tomorrow.id)]
        # A day nobody is scheduled on is simply empty.
        assert request_repo.list_by_follow_up_date("school-1", date(2026, 9, 3)) == []

    def test_it_is_tenant_scoped(self, session, request_repo) -> None:
        """P3 — the follow-up index is scoped by tenant like every other read;
        another school's call list is invisible, not merged in."""
        mine = self._at(DUE)
        theirs = self._at(DUE, tenant="school-2")
        request_repo.add(mine)
        SqlAlchemyAdmissionRequestRepository(session, tenant_id="school-2").add(theirs)
        session.commit()

        assert [str(x.id) for x in request_repo.list_by_follow_up_date(
            "school-1", DUE
        )] == [str(mine.id)]
        other = SqlAlchemyAdmissionRequestRepository(session, tenant_id="school-2")
        assert [str(x.id) for x in other.list_by_follow_up_date("school-2", DUE)] == [
            str(theirs.id)
        ]

    def test_ordering_is_longest_waiting_first(self, session, request_repo) -> None:
        """``created_at`` asc, ``id`` asc — the applicant who has been waiting
        longest is called first, and the tie-break is deterministic. This is
        the opposite of ``list_by_tenant``'s newest-first browse order,
        because a call list is worked from the top."""
        older = self._at(DUE)
        newer = self._at(DUE)
        older.created_at = datetime(2026, 8, 1, 9, 0, tzinfo=UTC)
        newer.created_at = datetime(2026, 8, 20, 9, 0, tzinfo=UTC)
        request_repo.add(newer)
        request_repo.add(older)
        session.commit()
        rows = request_repo.list_by_follow_up_date("school-1", DUE)
        assert [str(x.id) for x in rows] == [str(older.id), str(newer.id)]

    def test_a_reschedule_moves_the_request_to_the_new_day(
        self, session, request_repo,
    ) -> None:
        """§19.5 — the column is "never the place a correction is made": a
        changed follow-up date is a NEW attempt, and the projection follows the
        latest one, so the request leaves the old day's queue and joins the
        new day's."""
        r = self._at(DUE)
        request_repo.add(r)
        session.commit()

        loaded = request_repo.get_by_id(r.id)
        loaded.record_contact(result="no answer", next_follow_up_date=date(2026, 9, 8))
        request_repo.update(loaded)
        session.commit()

        assert request_repo.list_by_follow_up_date("school-1", DUE) == []
        assert [str(x.id) for x in request_repo.list_by_follow_up_date(
            "school-1", date(2026, 9, 8)
        )] == [str(r.id)]


class TestAdmissionNoteRepository:
    def test_add_get_and_list_by_request(self, session, request_repo, note_repo) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        note = _note(str(r.id), content="First")
        note2 = _note(str(r.id), content="Second")
        note_repo.add(note)
        note_repo.add(note2)
        session.commit()
        loaded = note_repo.get_by_id(note.id)
        assert loaded is not None
        assert loaded.content == "First"
        assert loaded.tenant_id == "school-1"
        assert loaded.created_by is None
        rows = note_repo.list_by_request("school-1", str(r.id))
        assert [n.content for n in rows] == ["First", "Second"]

    def test_list_by_request_is_tenant_scoped(
        self, session, request_repo, note_repo,
    ) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        note_repo.add(_note(str(r.id)))
        session.commit()
        note_id = None
        for row in session.execute(
            text("SELECT id FROM admission_notes")
        ):
            note_id = row.id
        other = SqlAlchemyAdmissionNoteRepository(session, tenant_id="school-2")
        assert other.list_by_request("school-2", str(r.id)) == []
        assert other.get_by_id(AdmissionNoteId(note_id)) is None

    def test_note_leaf_delete(self, session, request_repo, note_repo) -> None:
        r = _request()
        request_repo.add(r)
        session.commit()
        note = _note(str(r.id))
        note_repo.add(note)
        session.commit()
        note_repo.remove(note)
        session.commit()
        assert note_repo.get_by_id(note.id) is None

    def test_unscoped_write_refused(self, session) -> None:
        unscoped = SqlAlchemyAdmissionNoteRepository(session)
        with pytest.raises(ValueError):
            unscoped.add(_note("req-1"))
        with pytest.raises(ValueError):
            unscoped.remove(_note("req-1"))

    def test_no_version_column_on_notes(self, session) -> None:
        # ADR-033 §11 — the leaf has no ConcurrencyToken.
        cols = session.execute(
            text("PRAGMA table_info(admission_notes)")
        ).fetchall()
        names = [c[1] for c in cols]
        assert "version" not in names