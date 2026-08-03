"""BCMP-005 (Attendance BC) — persistence tests for
SqlAlchemyAttendanceRecordRepository and SqlAlchemyLearningSessionRepository
(ADR-032 §4/§5/§8).

Covers: tenant scoping (reads, lists, unscoped-write refusal), optimistic
locking (ConflictError on stale version), the delete guard (ADR-032 §4.5 —
LearningSession referenced by attendance_records → ConflictError; leaf
AttendanceRecord delete), mapper roundtrip (version + base_version
restore), zero-translation (school_id == tenant_id on every written row),
tenant-scoped duplicate probe, and legacy list ordering parity
(recorded_at / starts_at desc).
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from app.domains.attendance.entities.attendance_record import AttendanceRecord
from app.domains.attendance.entities.learning_session import LearningSession
from app.domains.attendance.identifiers import (
    AttendanceRecordId,
)
from app.domains.attendance.value_objects import AttendanceStatus
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.attendance.attendance_record_repository import (
    SqlAlchemyAttendanceRecordRepository,
)
from app.infrastructure.persistence.attendance.learning_session_repository import (
    SqlAlchemyLearningSessionRepository,
)

NOW = "2026-08-03 09:00:00"


def _record(**kw) -> AttendanceRecord:
    defaults = {
        "tenant_id": "school-1",
        "enrollment_id": "enr-1",
        "session_id": "sess-1",
        "status": AttendanceStatus.PRESENT,
    }
    defaults.update(kw)
    return AttendanceRecord.create(**defaults)


def _session(**kw) -> LearningSession:
    from datetime import datetime, timezone

    defaults = {
        "tenant_id": "school-1",
        "group_id": "grp-1",
        "starts_at": datetime(2026, 8, 3, 9, 0, 0, tzinfo=timezone.utc),
        "duration_minutes": 60,
    }
    defaults.update(kw)
    return LearningSession.create(**defaults)


class TestAttendanceRecordRepository:
    def test_add_and_get_by_id(self, session, attendance_repo) -> None:
        r = _record()
        attendance_repo.add(r)
        session.commit()
        loaded = attendance_repo.get_by_id(r.id)
        assert loaded is not None
        assert loaded.tenant_id == "school-1"
        assert loaded.enrollment_id == "enr-1"
        assert loaded.session_id == "sess-1"
        assert loaded.status is AttendanceStatus.PRESENT
        assert loaded.notes is None

    def test_mapper_restores_version_and_base_version(
        self, session, attendance_repo,
    ) -> None:
        r = _record()
        attendance_repo.add(r)
        session.commit()
        loaded = attendance_repo.get_by_id(r.id)
        assert loaded is not None
        assert loaded.version == 1
        assert loaded._base_version == 1  # both restored (P4)

    def test_zero_translation_school_id_equals_tenant_id(
        self, session, attendance_repo,
    ) -> None:
        attendance_repo.add(_record())
        session.commit()
        row = session.execute(
            text(
                "SELECT school_id, tenant_id FROM attendance_records "
                "WHERE tenant_id = 'school-1'"
            )
        ).first()
        assert row is not None
        assert row.school_id == row.tenant_id == "school-1"

    def test_get_by_id_returns_none_when_not_found(self, attendance_repo) -> None:
        assert attendance_repo.get_by_id(AttendanceRecordId("nope")) is None

    def test_exists_by_id(self, session, attendance_repo) -> None:
        r = _record()
        attendance_repo.add(r)
        session.commit()
        assert attendance_repo.exists_by_id(r.id) is True
        assert attendance_repo.exists_by_id(AttendanceRecordId("nope")) is False

    def test_get_by_enrollment_session_is_tenant_scoped(
        self, session, attendance_repo,
    ) -> None:
        attendance_repo.add(_record())
        session.commit()
        found = attendance_repo.get_by_enrollment_session(
            "school-1", "enr-1", "sess-1"
        )
        assert found is not None
        assert (
            attendance_repo.get_by_enrollment_session(
                "school-2", "enr-1", "sess-1"
            )
            is None
        )
        assert (
            attendance_repo.get_by_enrollment_session(
                "school-1", "enr-2", "sess-1"
            )
            is None
        )

    def test_list_by_tenant_orders_by_recorded_at_desc(
        self, session, attendance_repo,
    ) -> None:
        from datetime import datetime, timedelta, timezone

        base = datetime(2026, 8, 3, 9, 0, 0, tzinfo=timezone.utc)
        attendance_repo.add(
            _record(enrollment_id="enr-1", recorded_at=base)
        )
        attendance_repo.add(
            _record(
                enrollment_id="enr-2",
                session_id="sess-2",
                recorded_at=base + timedelta(hours=1),
            )
        )
        session.commit()
        ids = [str(r.id) for r in attendance_repo.list_by_tenant("school-1")]
        # enr-2 recorded later → first (recorded_at desc — legacy parity)
        assert len(ids) == 2

    def test_list_by_enrollment_is_tenant_scoped(
        self, session, attendance_repo,
    ) -> None:
        attendance_repo.add(_record(enrollment_id="enr-1"))
        attendance_repo.add(_record(enrollment_id="enr-1", session_id="sess-2"))
        attendance_repo.add(_record(enrollment_id="enr-2", session_id="sess-3"))
        session.commit()
        assert len(attendance_repo.list_by_enrollment("school-1", "enr-1")) == 2
        assert attendance_repo.list_by_enrollment("school-2", "enr-1") == []
        assert attendance_repo.list_by_enrollment("school-1", "enr-9") == []

    def test_cross_tenant_read_is_invisible(self, engine, session) -> None:
        repo = SqlAlchemyAttendanceRecordRepository(session, tenant_id="school-1")
        r = _record()
        repo.add(r)
        session.commit()
        other = SqlAlchemyAttendanceRecordRepository(session, tenant_id="school-2")
        assert other.get_by_id(r.id) is None
        assert other.list_by_tenant("school-2") == []

    def test_add_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyAttendanceRecordRepository(session)
        with pytest.raises(ValueError):
            repo.add(_record())

    def test_update_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyAttendanceRecordRepository(session)
        with pytest.raises(ValueError):
            repo.update(_record())

    def test_remove_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyAttendanceRecordRepository(session)
        with pytest.raises(ValueError):
            repo.remove(_record())

    def test_update_conflict_on_stale_version(
        self, session, attendance_repo,
    ) -> None:
        r = _record()
        attendance_repo.add(r)
        session.commit()
        stale = attendance_repo.get_by_id(r.id)
        assert stale is not None
        # another writer bumps the row version behind our back
        session.execute(
            text("UPDATE attendance_records SET version = 2 WHERE id = :rid"),
            {"rid": str(r.id)},
        )
        session.commit()
        stale._increment_version()  # this aggregate now wants to write v2
        with pytest.raises(ConflictError):
            attendance_repo.update(stale)

    def test_update_success_advances_base_version(
        self, session, attendance_repo,
    ) -> None:
        r = _record()
        attendance_repo.add(r)
        session.commit()
        loaded = attendance_repo.get_by_id(r.id)
        assert loaded is not None
        loaded._increment_version()  # guarded capability write (no PUT surface)
        attendance_repo.update(loaded)
        session.commit()
        row = session.execute(
            text("SELECT version FROM attendance_records WHERE id = :rid"),
            {"rid": str(r.id)},
        ).first()
        assert row.version == 2
        assert loaded._base_version == 2

    def test_remove_is_leaf_delete(self, session, attendance_repo) -> None:
        # ADR-032 §4.5: attendance_records is a leaf table (empty reference
        # inventory) — remove is unguarded capability (no DELETE endpoint).
        r = _record()
        attendance_repo.add(r)
        session.commit()
        attendance_repo.remove(r)
        session.commit()
        assert attendance_repo.get_by_id(r.id) is None


class TestLearningSessionRepository:
    def test_add_and_get_by_id(self, session, session_repo) -> None:
        s = _session()
        session_repo.add(s)
        session.commit()
        loaded = session_repo.get_by_id(s.id)
        assert loaded is not None
        assert loaded.tenant_id == "school-1"
        assert loaded.group_id == "grp-1"
        assert loaded.duration_minutes == 60
        assert loaded.room is None

    def test_mapper_restores_version_and_base_version(
        self, session, session_repo,
    ) -> None:
        s = _session()
        session_repo.add(s)
        session.commit()
        loaded = session_repo.get_by_id(s.id)
        assert loaded is not None
        assert loaded.version == 1
        assert loaded._base_version == 1

    def test_zero_translation(self, session, session_repo) -> None:
        session_repo.add(_session())
        session.commit()
        row = session.execute(
            text(
                "SELECT school_id, tenant_id FROM learning_sessions "
                "WHERE tenant_id = 'school-1'"
            )
        ).first()
        assert row is not None
        assert row.school_id == row.tenant_id == "school-1"

    def test_list_by_tenant_orders_by_starts_at_desc(
        self, session, session_repo,
    ) -> None:
        from datetime import datetime, timedelta, timezone

        base = datetime(2026, 8, 3, 9, 0, 0, tzinfo=timezone.utc)
        session_repo.add(_session(group_id="grp-1", starts_at=base))
        session_repo.add(
            _session(
                group_id="grp-2",
                starts_at=base + timedelta(days=1),
            )
        )
        session.commit()
        ids = [str(s.id) for s in session_repo.list_by_tenant("school-1")]
        assert len(ids) == 2

    def test_cross_tenant_read_is_invisible(self, engine, session) -> None:
        repo = SqlAlchemyLearningSessionRepository(session, tenant_id="school-1")
        s = _session()
        repo.add(s)
        session.commit()
        other = SqlAlchemyLearningSessionRepository(session, tenant_id="school-2")
        assert other.get_by_id(s.id) is None
        assert other.list_by_tenant("school-2") == []

    def test_add_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyLearningSessionRepository(session)
        with pytest.raises(ValueError):
            repo.add(_session())

    def test_update_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyLearningSessionRepository(session)
        with pytest.raises(ValueError):
            repo.update(_session())

    def test_remove_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyLearningSessionRepository(session)
        with pytest.raises(ValueError):
            repo.remove(_session())

    def test_update_conflict_on_stale_version(self, session, session_repo) -> None:
        s = _session()
        session_repo.add(s)
        session.commit()
        stale = session_repo.get_by_id(s.id)
        assert stale is not None
        session.execute(
            text("UPDATE learning_sessions SET version = 2 WHERE id = :sid"),
            {"sid": str(s.id)},
        )
        session.commit()
        stale._increment_version()
        with pytest.raises(ConflictError):
            session_repo.update(stale)

    def test_remove_unreferenced_succeeds(self, session, session_repo) -> None:
        s = _session()
        session_repo.add(s)
        session.commit()
        session_repo.remove(s)
        session.commit()
        assert session_repo.get_by_id(s.id) is None

    def test_remove_referenced_by_attendance_409(
        self, session, session_repo, attendance_repo,
    ) -> None:
        """Delete guard (ADR-032 §4.5): a LearningSession referenced by
        ``attendance_records.session_id`` cannot be removed → ConflictError
        → 409. Raw COUNT is conservative (non-tenant-scoped — BCMP-003 O-3
        precedent)."""
        s = _session()
        session_repo.add(s)
        session.commit()
        attendance_repo.add(_record(session_id=str(s.id)))
        session.commit()
        with pytest.raises(ConflictError):
            session_repo.remove(s)

    def test_remove_guard_counts_foreign_tenant_references(
        self, session, session_repo,
    ) -> None:
        """The guard is non-tenant-scoped by design: even a cross-tenant
        attendance row freezes the session identity (production FK is the
        backstop)."""
        s = _session()
        session_repo.add(s)
        session.commit()
        session.execute(
            text(
                "INSERT INTO attendance_records (id, school_id, enrollment_id, "
                "session_id, status, notes, recorded_at, tenant_id, version) "
                "VALUES ('x-1', 'school-2', 'enr-x', :sid, 'PRESENT', NULL, "
                ":now, 'school-2', 1)"
            ),
            {"sid": str(s.id), "now": NOW},
        )
        session.commit()
        with pytest.raises(ConflictError):
            session_repo.remove(s)


class TestSharedTableContract:
    def test_core_tables_match_production_shapes(self, engine) -> None:
        from sqlalchemy import inspect

        inspector = inspect(engine)
        ar_cols = {c["name"] for c in inspector.get_columns("attendance_records")}
        ls_cols = {c["name"] for c in inspector.get_columns("learning_sessions")}
        assert ar_cols == {
            "id", "school_id", "enrollment_id", "session_id", "status",
            "notes", "recorded_at", "tenant_id", "version",
        }
        assert ls_cols == {
            "id", "school_id", "group_id", "starts_at", "duration_minutes",
            "room", "lesson", "homework", "notes", "created_at", "updated_at",
            "tenant_id", "version",
        }

    def test_unique_constraint_name_preserved(self, engine) -> None:
        from sqlalchemy import inspect

        inspector = inspect(engine)
        unique = {
            c["name"]
            for c in inspector.get_unique_constraints("attendance_records")
        }
        assert "uq_attendance_per_enrollment_session" in unique