"""BCMP-005 (Attendance BC) — application handler tests (ADR-032 §5/§6).

Covers: CreateLearningSession (group same-tenant parity → NOT_FOUND 404;
duration validation → VALIDATION; post-commit LearningSessionCreated),
RecordAttendance (full invariant matrix — enrollment/session 404 parity,
enrollment ACTIVE → CONFLICT 409, enrollment↔session group match →
INVALID_STATE 422, duplicate → CONFLICT 409; post-commit
AttendanceRecorded), ListLearningSessions (tenant-scoped), and
ListEnrollmentAttendance (enrollment ownership parity → NOT_FOUND 404;
tenant-scoped list).
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.domains.attendance.value_objects import AttendanceStatus
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.attendance.attendance_record_repository import (
    SqlAlchemyAttendanceRecordRepository,
)
from app.infrastructure.persistence.attendance.learning_session_repository import (
    SqlAlchemyLearningSessionRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.group import Group, GroupStatus
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.group_repository import GroupRepository

NOW = datetime(2026, 8, 3, 9, 0, 0, tzinfo=UTC)


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


@pytest.fixture
def publisher():
    return InMemoryEventPublisher()


def _seed_group(session, group_id="grp-a", tenant="tenant-a", code="G-1") -> None:
    s = Session(session.get_bind())
    try:
        s.add(
            Group(
                id=group_id,
                school_id=tenant,
                tenant_id=tenant,
                version=1,
                subject_id="subj-1",
                program_id="prog-1",
                level_id="lvl-1",
                code=code,
                name="Alpha",
                status=GroupStatus.ACTIVE,
            )
        )
        s.commit()
    finally:
        s.close()


def _seed_enrollment(
    session,
    enrollment_id="enr-a",
    tenant="tenant-a",
    status=EnrollmentStatus.ACTIVE,
    current_group_id="grp-a",
) -> None:
    s = Session(session.get_bind())
    try:
        s.add(
            Enrollment(
                id=enrollment_id,
                school_id=tenant,
                tenant_id=tenant,
                version=1,
                student_id="stu-1",
                subject_id="subj-1",
                program_id="prog-1",
                level_id="lvl-1",
                current_group_id=current_group_id,
                status=status,
            )
        )
        s.commit()
    finally:
        s.close()


def _app(session, publisher, tenant="tenant-a"):
    from app.application.attendance.commands import (
        CreateLearningSessionCommand,
        RecordAttendanceCommand,
    )
    from app.application.attendance.handlers import (
        CreateLearningSessionHandler,
        ListEnrollmentAttendanceHandler,
        ListLearningSessionsHandler,
        RecordAttendanceHandler,
        _AttendanceRecordValidator,
        _LearningSessionReferenceValidator,
    )
    from app.application.attendance.queries import (
        ListEnrollmentAttendanceQuery,
        ListLearningSessionsQuery,
    )

    session_repo = SqlAlchemyLearningSessionRepository(session, tenant_id=tenant)
    attendance_repo = SqlAlchemyAttendanceRecordRepository(session, tenant_id=tenant)
    uow = SessionUnitOfWork(session)
    return {
        "create_session": CreateLearningSessionHandler(
            session_repo, uow, publisher, DomainEventDispatcher(),
            _LearningSessionReferenceValidator(GroupRepository(session)),
        ),
        "record_attendance": RecordAttendanceHandler(
            attendance_repo, uow, publisher, DomainEventDispatcher(),
            _AttendanceRecordValidator(
                EnrollmentRepository(session), session_repo, attendance_repo
            ),
        ),
        "list_sessions": ListLearningSessionsHandler(session_repo),
        "list_enrollment_attendance": ListEnrollmentAttendanceHandler(
            attendance_repo, EnrollmentRepository(session)
        ),
        "commands": {
            "create_session": CreateLearningSessionCommand,
            "record_attendance": RecordAttendanceCommand,
            "list_sessions": ListLearningSessionsQuery,
            "list_enrollment_attendance": ListEnrollmentAttendanceQuery,
        },
    }


class TestCreateLearningSession:
    def test_creates_session(self, session, publisher):
        from app.domains.attendance.events import LearningSessionCreated

        _seed_group(session)
        app = _app(session, publisher)
        captured = []
        publisher.subscribe(LearningSessionCreated, captured.append)
        res = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a",
                group_id="grp-a",
                starts_at=NOW,
                duration_minutes=60,
                room="R1",
                lesson="Algebra",
            )
        )
        assert res.is_success
        dto = res.unwrap()
        assert dto.tenant_id == "tenant-a"
        assert dto.group_id == "grp-a"
        assert dto.duration_minutes == 60
        assert dto.room == "R1"
        assert dto.lesson == "Algebra"
        assert len(captured) == 1
        assert captured[0].tenant_id == "tenant-a"
        assert captured[0].session_id == dto.id

    def test_group_missing_not_found(self, session, publisher):
        app = _app(session, publisher)
        res = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a", group_id="nope",
                starts_at=NOW, duration_minutes=60,
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "NOT_FOUND"

    def test_group_foreign_tenant_not_found(self, session, publisher):
        # Legacy parity: group exists but belongs to another tenant → 404
        # (GroupNotFoundException).
        _seed_group(session, tenant="tenant-b")
        app = _app(session, publisher, tenant="tenant-a")
        res = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-a",
                starts_at=NOW, duration_minutes=60,
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "NOT_FOUND"

    def test_invalid_duration_validation(self, session, publisher):
        _seed_group(session)
        app = _app(session, publisher)
        res = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-a",
                starts_at=NOW, duration_minutes=0,
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "VALIDATION"


class TestRecordAttendance:
    def _setup(self, session, publisher):
        _seed_group(session)
        _seed_enrollment(session)
        return _app(session, publisher)

    def test_records_attendance(self, session, publisher):
        from app.domains.attendance.events import AttendanceRecorded

        app = self._setup(session, publisher)
        captured = []
        publisher.subscribe(AttendanceRecorded, captured.append)
        created = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-a",
                starts_at=NOW, duration_minutes=60,
            )
        )
        session_id = created.unwrap().id
        res = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a",
                enrollment_id="enr-a",
                session_id=session_id,
                status=AttendanceStatus.PRESENT,
                notes="on time",
                recorded_by="user-9",
            )
        )
        assert res.is_success
        dto = res.unwrap()
        assert dto.enrollment_id == "enr-a"
        assert dto.session_id == session_id
        assert dto.status.value == "PRESENT"
        assert dto.notes == "on time"
        assert len(captured) == 1
        ev = captured[0]
        assert ev.attendance_id == dto.id
        assert ev.tenant_id == "tenant-a"
        assert ev.enrollment_id == "enr-a"
        assert ev.session_id == session_id
        assert ev.recorded_by == "user-9"

    def test_enrollment_missing_not_found(self, session, publisher):
        _seed_group(session)
        app = _app(session, publisher)
        res = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="nope",
                session_id="sess-1", status=AttendanceStatus.PRESENT,
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "NOT_FOUND"

    def test_enrollment_foreign_tenant_not_found(self, session, publisher):
        # Legacy parity: enrollment exists but belongs to another tenant →
        # 404 (EnrollmentNotFoundException).
        _seed_group(session)
        _seed_enrollment(session, tenant="tenant-b")
        app = _app(session, publisher, tenant="tenant-a")
        res = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-a",
                session_id="sess-1", status=AttendanceStatus.PRESENT,
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "NOT_FOUND"

    def test_session_missing_not_found(self, session, publisher):
        _seed_group(session)
        _seed_enrollment(session)
        app = _app(session, publisher)
        res = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-a",
                session_id="nope", status=AttendanceStatus.PRESENT,
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "NOT_FOUND"

    def test_session_foreign_tenant_not_found(self, session, publisher):
        _seed_group(session)
        _seed_enrollment(session)
        app_a = _app(session, publisher, tenant="tenant-a")
        created = app_a["create_session"].handle(
            app_a["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-a",
                starts_at=NOW, duration_minutes=60,
            )
        )
        session_id = created.unwrap().id
        app_b = _app(session, publisher, tenant="tenant-b")
        res = app_b["record_attendance"].handle(
            app_b["commands"]["record_attendance"](
                tenant_id="tenant-b", enrollment_id="enr-a",
                session_id=session_id, status=AttendanceStatus.PRESENT,
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "NOT_FOUND"

    def test_enrollment_not_active_conflict(self, session, publisher):
        _seed_group(session)
        _seed_enrollment(session, status=EnrollmentStatus.PAUSED)
        app = _app(session, publisher)
        created = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-a",
                starts_at=NOW, duration_minutes=60,
            )
        )
        res = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-a",
                session_id=created.unwrap().id, status=AttendanceStatus.PRESENT,
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "CONFLICT"

    def test_group_mismatch_invalid_state(self, session, publisher):
        _seed_group(session)
        _seed_group(session, group_id="grp-b", code="G-2")
        _seed_enrollment(session, current_group_id="grp-a")
        app = _app(session, publisher)
        created = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-b",
                starts_at=NOW, duration_minutes=60,
            )
        )
        # enrollment.current_group_id (grp-a) != session.group_id (grp-b)
        res = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-a",
                session_id=created.unwrap().id, status=AttendanceStatus.PRESENT,
            )
        )
        assert res.is_failure
        assert res.error_or_none().code == "INVALID_STATE"

    def test_duplicate_conflict(self, session, publisher):
        app = self._setup(session, publisher)
        created = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-a",
                starts_at=NOW, duration_minutes=60,
            )
        )
        session_id = created.unwrap().id
        first = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-a",
                session_id=session_id, status=AttendanceStatus.PRESENT,
            )
        )
        assert first.is_success
        second = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-a",
                session_id=session_id, status=AttendanceStatus.LATE,
            )
        )
        assert second.is_failure
        assert second.error_or_none().code == "CONFLICT"

    def test_same_session_different_enrollment_ok(self, session, publisher):
        _seed_group(session)
        _seed_enrollment(session, enrollment_id="enr-a")
        _seed_enrollment(session, enrollment_id="enr-b")
        app = _app(session, publisher)
        created = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-a",
                starts_at=NOW, duration_minutes=60,
            )
        )
        session_id = created.unwrap().id
        a = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-a",
                session_id=session_id, status=AttendanceStatus.PRESENT,
            )
        )
        b = app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-b",
                session_id=session_id, status=AttendanceStatus.ABSENT,
            )
        )
        assert a.is_success and b.is_success


class TestListLearningSessions:
    def test_list_is_tenant_scoped(self, session, publisher):
        _seed_group(session)
        app_a = _app(session, publisher, tenant="tenant-a")
        app_a["create_session"].handle(
            app_a["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-a",
                starts_at=NOW, duration_minutes=60,
            )
        )
        res = app_a["list_sessions"].handle(
            app_a["commands"]["list_sessions"](tenant_id="tenant-a")
        )
        assert res.is_success
        assert len(res.unwrap()) == 1
        res_b = app_a["list_sessions"].handle(
            app_a["commands"]["list_sessions"](tenant_id="tenant-b")
        )
        assert res_b.is_success
        assert res_b.unwrap() == []


class TestListEnrollmentAttendance:
    def test_list_scoped_to_enrollment_and_tenant(self, session, publisher):
        app = TestRecordAttendance()._setup(session, publisher)
        created = app["create_session"].handle(
            app["commands"]["create_session"](
                tenant_id="tenant-a", group_id="grp-a",
                starts_at=NOW, duration_minutes=60,
            )
        )
        session_id = created.unwrap().id
        app["record_attendance"].handle(
            app["commands"]["record_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-a",
                session_id=session_id, status=AttendanceStatus.PRESENT,
            )
        )
        res = app["list_enrollment_attendance"].handle(
            app["commands"]["list_enrollment_attendance"](
                tenant_id="tenant-a", enrollment_id="enr-a"
            )
        )
        assert res.is_success
        records = res.unwrap()
        assert len(records) == 1
        assert records[0].enrollment_id == "enr-a"
        # foreign enrollment → NOT_FOUND (legacy ownership parity)
        res_foreign = app["list_enrollment_attendance"].handle(
            app["commands"]["list_enrollment_attendance"](
                tenant_id="tenant-a", enrollment_id="nope"
            )
        )
        assert res_foreign.is_failure
        assert res_foreign.error_or_none().code == "NOT_FOUND"
        # missing enrollment in a different tenant → NOT_FOUND
        res_other = app["list_enrollment_attendance"].handle(
            app["commands"]["list_enrollment_attendance"](
                tenant_id="tenant-b", enrollment_id="enr-a"
            )
        )
        assert res_other.is_failure
        assert res_other.error_or_none().code == "NOT_FOUND"
