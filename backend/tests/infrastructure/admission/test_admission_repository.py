from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.entities.person import Person
from app.domains.admission.value_objects.desired_program import DesiredProgram
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import UserId
from app.infrastructure.persistence.admission.admission_repository import (
    SqlAlchemyAdmissionRepository,
)


def _create_request(
    code: str = "ENG",
    name: str = "English",
    request_id: str | None = None,
) -> AdmissionRequest:
    person = Person(id=uuid4(), first_name="John", last_name="Doe", email="j@t.com", phone="+213555123456")
    dp = DesiredProgram(program_code=code, program_name=name)
    request = AdmissionRequest.create(person=person, desired_program=dp, request_id=request_id)
    request.pull_events()
    return request


class TestSqlAlchemyAdmissionRepository:
    def test_add_and_get_by_id(self, repo: SqlAlchemyAdmissionRepository, session):
        request = _create_request("ENG", "English")
        repo.add(request)
        session.flush()

        loaded = repo.get_by_id(request.id)
        assert loaded is not None
        assert loaded.desired_program.program_code == "ENG"
        assert loaded.status == "NEW"
        assert loaded.version == 1

    def test_get_by_id_returns_none_when_not_found(self, repo: SqlAlchemyAdmissionRepository):
        loaded = repo.get_by_id("nonexistent")
        assert loaded is None

    def test_update_scalar_fields(self, repo: SqlAlchemyAdmissionRepository, session):
        request = _create_request("ENG", "English")
        repo.add(request)
        session.flush()

        loaded = repo.get_by_id(request.id)
        assert loaded is not None
        loaded.queue()
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(request.id)
        assert reloaded is not None
        assert reloaded.status == "WAITING"
        assert reloaded.version == 2

    def test_update_with_contact_attempts(self, repo: SqlAlchemyAdmissionRepository, session):
        request = _create_request("ENG", "English")
        repo.add(request)
        session.flush()

        loaded = repo.get_by_id(request.id)
        assert loaded is not None
        from datetime import datetime, timezone
        loaded.queue()
        loaded.schedule_contact(scheduled_at=datetime.now(timezone.utc), scheduled_by="Agent")
        loaded.record_contact(result="Reached", contacted_by="Agent")
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(request.id)
        assert reloaded is not None
        assert len(reloaded.contact_attempts) == 1
        assert reloaded.contact_attempts[0].result == "Reached"

    def test_update_with_notes(self, repo: SqlAlchemyAdmissionRepository, session):
        request = _create_request("ENG", "English")
        repo.add(request)
        session.flush()

        loaded = repo.get_by_id(request.id)
        assert loaded is not None
        loaded.add_note(content="Test note", created_at=datetime.now(timezone.utc), created_by=UserId("Agent"))
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(request.id)
        assert reloaded is not None
        assert len(reloaded.notes) == 1
        assert reloaded.notes[0].content == "Test note"
        assert reloaded.notes[0].audit_info is not None
        assert reloaded.notes[0].audit_info.created_by == UserId("Agent")

    def test_note_persistence_across_updates(self, repo: SqlAlchemyAdmissionRepository, session):
        request = _create_request("ENG", "English")
        repo.add(request)
        session.flush()

        loaded = repo.get_by_id(request.id)
        assert loaded is not None
        loaded.add_note(content="First note", created_at=datetime.now(timezone.utc), created_by=UserId("Agent"))
        repo.update(loaded)
        session.flush()

        loaded = repo.get_by_id(request.id)
        assert loaded is not None
        loaded.add_note(content="Second note", created_at=datetime.now(timezone.utc), created_by=UserId("Admin"))
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(request.id)
        assert reloaded is not None
        assert len(reloaded.notes) == 2

    def test_optimistic_locking_conflict(self, repo: SqlAlchemyAdmissionRepository, session):
        request = _create_request("ENG", "English")
        repo.add(request)
        session.flush()

        session.expire_all()

        obj1 = repo.get_by_id(request.id)
        obj2 = repo.get_by_id(request.id)
        assert obj1 is not None
        assert obj2 is not None

        obj1.queue()
        repo.update(obj1)
        session.flush()

        obj2.queue()
        with pytest.raises(ConflictError):
            repo.update(obj2)

    def test_list_by_status(self, repo: SqlAlchemyAdmissionRepository, session):
        r1 = _create_request("ENG", "English", "req-1")
        r2 = _create_request("FR", "French", "req-2")
        repo.add(r1)
        repo.add(r2)
        session.flush()

        loaded = repo.get_by_id("req-1")
        assert loaded is not None
        loaded.queue()
        repo.update(loaded)
        session.flush()

        waiting = repo.list_by_status("WAITING")
        assert len(waiting) == 1
        assert waiting[0].id == "req-1"

    def test_list_by_status_returns_empty(self, repo: SqlAlchemyAdmissionRepository):
        results = repo.list_by_status("CONTACTED")
        assert results == []

    def test_exists_by_person_email(self, repo: SqlAlchemyAdmissionRepository, session):
        request = _create_request("ENG", "English")
        repo.add(request)
        session.flush()

        assert repo.exists_by_person_email("j@t.com") is True
        assert repo.exists_by_person_email("none@test.com") is False

    def test_exists_by_id(self, repo: SqlAlchemyAdmissionRepository, session):
        request = _create_request("ENG", "English")
        repo.add(request)
        session.flush()

        assert repo.exists_by_id(request.id) is True
        assert repo.exists_by_id("not-found") is False

    def test_list_all(self, repo: SqlAlchemyAdmissionRepository, session):
        repo.add(_create_request("ENG", "English"))
        repo.add(_create_request("FR", "French"))
        session.flush()

        all_reqs = repo.list_all()
        assert len(all_reqs) == 2
        codes = {r.desired_program.program_code for r in all_reqs}
        assert codes == {"ENG", "FR"}

    def test_list_all_returns_empty(self, repo: SqlAlchemyAdmissionRepository):
        results = repo.list_all()
        assert results == []

    def test_remove(self, repo: SqlAlchemyAdmissionRepository, session):
        request = _create_request("ENG", "English")
        repo.add(request)
        session.flush()

        repo.remove(request)
        session.flush()

        assert repo.get_by_id(request.id) is None

    def test_next_id_returns_uuid_string(self, repo: SqlAlchemyAdmissionRepository):
        id1 = repo.next_id()
        id2 = repo.next_id()
        assert id1 != id2
        UUID(id1)
        UUID(id2)
