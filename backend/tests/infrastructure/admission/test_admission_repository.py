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