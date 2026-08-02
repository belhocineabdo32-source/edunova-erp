from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.domains.attendance.entities.session_attendance import SessionAttendance
from app.domains.shared.exceptions import ConflictError


class TestSqlAlchemyAttendanceRepository:
    def test_add_and_get_by_id(self, repo):
        session = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1", "s2"],
        )
        session.pull_events()
        repo.add(session)

        loaded = repo.get_by_id(session.id)
        assert loaded is not None
        assert loaded.lesson_id == "l1"
        assert loaded.group_id == "g1"
        assert loaded.status == "RECORDING"
        assert len(loaded.entries) == 2

    def test_get_by_id_returns_none_when_not_found(self, repo):
        loaded = repo.get_by_id("not-found")
        assert loaded is None

    def test_update_scalar_fields(self, repo, session):
        obj = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        obj.pull_events()
        repo.add(obj)
        session.flush()

        loaded = repo.get_by_id(obj.id)
        assert loaded is not None
        loaded.publish(published_by="admin")
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(obj.id)
        assert reloaded is not None
        assert reloaded.status == "PUBLISHED"
        assert reloaded.version == 2

    def test_optimistic_locking_conflict(self, repo, session):
        obj = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        obj.pull_events()
        repo.add(obj)
        session.flush()

        a1 = repo.get_by_id(obj.id)
        a2 = repo.get_by_id(obj.id)
        a1.publish(published_by="admin")
        a1.pull_events()
        repo.update(a1)
        session.flush()

        with pytest.raises(ConflictError):
            a2.publish(published_by="teacher")
            a2.pull_events()
            repo.update(a2)

    def test_update_entries(self, repo, session):
        obj = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        obj.pull_events()
        repo.add(obj)
        session.flush()

        loaded = repo.get_by_id(obj.id)
        assert loaded is not None
        loaded.record_present(student_id="s1", recorded_by="teacher1")
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(obj.id)
        assert reloaded is not None
        entry = reloaded.entries["s1"]
        assert entry.status == "PRESENT"
        assert entry.recorded_by == "teacher1"

    def test_list_by_status(self, repo):
        a1 = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = SessionAttendance.create(
            lesson_id="l2", group_id="g2",
            date=datetime(2026, 8, 2, tzinfo=timezone.utc),
            student_ids=["s2"],
        )
        a2.pull_events()
        a1.publish(published_by="admin")
        a1.pull_events()
        repo.add(a1)
        repo.add(a2)

        recording = repo.list_by_status("RECORDING")
        assert len(recording) == 1
        assert recording[0].id == a2.id

        published = repo.list_by_status("PUBLISHED")
        assert len(published) == 1
        assert published[0].id == a1.id

    def test_list_by_group(self, repo):
        a1 = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = SessionAttendance.create(
            lesson_id="l2", group_id="g2",
            date=datetime(2026, 8, 2, tzinfo=timezone.utc),
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)

        result = repo.list_by_group("g1")
        assert len(result) == 1
        assert result[0].id == a1.id

    def test_list_by_lesson(self, repo):
        a1 = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = SessionAttendance.create(
            lesson_id="l2", group_id="g2",
            date=datetime(2026, 8, 2, tzinfo=timezone.utc),
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)

        result = repo.list_by_lesson("l1")
        assert len(result) == 1
        assert result[0].id == a1.id

    def test_list_all(self, repo):
        a1 = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = SessionAttendance.create(
            lesson_id="l2", group_id="g2",
            date=datetime(2026, 8, 2, tzinfo=timezone.utc),
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)

        all_items = repo.list_all()
        assert len(all_items) == 2

    def test_remove(self, repo):
        obj = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        obj.pull_events()
        repo.add(obj)
        assert repo.get_by_id(obj.id) is not None

        repo.remove(obj)
        assert repo.get_by_id(obj.id) is None

    def test_next_id_returns_uuid_string(self, repo):
        next_id = repo.next_id()
        assert isinstance(next_id, str)
        assert len(next_id) == 36

    def test_exists(self, repo):
        obj = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        obj.pull_events()
        repo.add(obj)

        assert repo.exists(id=obj.id) is True
        assert repo.exists(id="not-found") is False

    def test_exists_by_id(self, repo):
        obj = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        obj.pull_events()
        repo.add(obj)

        assert repo.exists_by_id(obj.id) is True
        assert repo.exists_by_id("not-found") is False

    def test_get(self, repo):
        obj = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        obj.pull_events()
        repo.add(obj)

        loaded = repo.get(obj.id)
        assert loaded is not None
        assert loaded.id == obj.id

    def test_full_lifecycle_persistence(self, repo, session):
        session_obj = SessionAttendance.create(
            lesson_id="l1", group_id="g1",
            date=datetime(2026, 8, 1, tzinfo=timezone.utc),
            student_ids=["s1"],
        )
        session_obj.pull_events()
        repo.add(session_obj)
        session.flush()

        loaded = repo.get_by_id(session_obj.id)
        assert loaded is not None
        loaded.record_present(student_id="s1", recorded_by="teacher1")
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        loaded2 = repo.get_by_id(session_obj.id)
        assert loaded2 is not None
        loaded2.publish(published_by="admin")
        loaded2.pull_events()
        repo.update(loaded2)
        session.flush()

        loaded3 = repo.get_by_id(session_obj.id)
        assert loaded3 is not None
        loaded3.correct(correction_reason="Wrong status", corrected_by="admin")
        loaded3.pull_events()
        repo.update(loaded3)
        session.flush()

        reloaded = repo.get_by_id(session_obj.id)
        assert reloaded is not None
        assert reloaded.status == "CORRECTED"
        assert reloaded.version == 4
        entry = reloaded.entries["s1"]
        assert entry.status == "PRESENT"
        assert len(entry.history) == 1
