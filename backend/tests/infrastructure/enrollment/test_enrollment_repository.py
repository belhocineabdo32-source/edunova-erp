import pytest

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import EnrollmentId
from app.infrastructure.persistence.enrollment.enrollment_repository import (
    SqlAlchemyEnrollmentRepository,
)


class TestSqlAlchemyEnrollmentRepository:
    def test_add_and_get_by_id(self, repo):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        repo.add(enrollment)

        loaded = repo.get_by_id(enrollment.id)
        assert loaded is not None
        assert loaded.student_id == "s1"
        assert loaded.group_id == "g1"
        assert loaded.level_code == "LVL-1"
        assert loaded.status == "PENDING"

    def test_get_by_id_returns_none_when_not_found(self, repo):
        loaded = repo.get_by_id(EnrollmentId("not-found"))
        assert loaded is None

    def test_update_scalar_fields(self, repo, session):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        loaded = repo.get_by_id(enrollment.id)
        assert loaded is not None
        loaded.activate()
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(enrollment.id)
        assert reloaded is not None
        assert reloaded.status == "ACTIVE"
        assert reloaded.version == 2

    def test_optimistic_locking_conflict(self, repo, session):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        e1 = repo.get_by_id(enrollment.id)
        e2 = repo.get_by_id(enrollment.id)
        e1.activate()
        e1.pull_events()
        repo.update(e1)
        session.flush()

        with pytest.raises(ConflictError):
            e2.activate()
            e2.pull_events()
            repo.update(e2)

    def test_list_by_status(self, repo):
        e1 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g1", level_code="LVL-1")
        e1.pull_events()
        e2 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s2", group_id="g2", level_code="LVL-1")
        e2.pull_events()
        e1.activate()
        e1.pull_events()
        repo.add(e1)
        repo.add(e2)

        active = repo.list_by_status("ACTIVE")
        assert len(active) == 1
        assert active[0].id == e1.id

    def test_list_by_status_returns_empty(self, repo):
        result = repo.list_by_status("ACTIVE")
        assert len(result) == 0

    def test_list_by_student(self, repo):
        e1 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g1", level_code="LVL-1")
        e1.pull_events()
        e2 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s2", group_id="g2", level_code="LVL-1")
        e2.pull_events()
        e3 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g3", level_code="LVL-2")
        e3.pull_events()
        repo.add(e1)
        repo.add(e2)
        repo.add(e3)

        result = repo.list_by_student("s1")
        assert len(result) == 2

    def test_list_by_student_returns_empty(self, repo):
        result = repo.list_by_student("not-found")
        assert len(result) == 0

    def test_list_by_group(self, repo):
        e1 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g1", level_code="LVL-1")
        e1.pull_events()
        e2 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s2", group_id="g2", level_code="LVL-1")
        e2.pull_events()
        repo.add(e1)
        repo.add(e2)

        result = repo.list_by_group("g1")
        assert len(result) == 1
        assert result[0].id == e1.id

    def test_list_all(self, repo):
        e1 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g1", level_code="LVL-1")
        e1.pull_events()
        e2 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s2", group_id="g2", level_code="LVL-1")
        e2.pull_events()
        repo.add(e1)
        repo.add(e2)

        all_items = repo.list_all()
        assert len(all_items) == 2

    def test_list_all_returns_empty(self, repo):
        result = repo.list_all()
        assert len(result) == 0

    def test_remove(self, repo):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        repo.add(enrollment)
        assert repo.get_by_id(enrollment.id) is not None

        repo.remove(enrollment)
        assert repo.get_by_id(enrollment.id) is None

    def test_remove_is_tenant_scoped(self, repo, session):
        """BCMP-002A F-3 — remove() must not delete another tenant's row."""
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        other = SqlAlchemyEnrollmentRepository(session, tenant_id="tenant-2")
        other.remove(enrollment)
        session.flush()
        assert repo.get_by_id(enrollment.id) is not None  # untouched

        repo.remove(enrollment)
        session.flush()
        assert repo.get_by_id(enrollment.id) is None

    def test_unscoped_writes_refused(self, repo, session):
        """BCMP-002A F-3 — every write path refuses an unscoped repository."""
        unscoped = SqlAlchemyEnrollmentRepository(session)
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        with pytest.raises(ValueError):
            unscoped.add(enrollment)
        repo.add(enrollment)
        session.flush()
        loaded = repo.get_by_id(enrollment.id)
        assert loaded is not None
        with pytest.raises(ValueError):
            unscoped.update(loaded)
        with pytest.raises(ValueError):
            unscoped.remove(loaded)

    def test_list_assignments_is_tenant_scoped(self, repo, session):
        """BCMP-002A F-4 — assignment history is tenant-isolated."""
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        assert len(repo.list_assignments(enrollment.id)) == 1
        other = SqlAlchemyEnrollmentRepository(session, tenant_id="tenant-2")
        assert other.list_assignments(enrollment.id) == []

    def test_next_id_returns_enrollment_id(self, repo):
        next_id = repo.next_id()
        assert isinstance(next_id, EnrollmentId)

    def test_exists_by_id(self, repo):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        repo.add(enrollment)

        assert repo.exists(id=enrollment.id) is True
        assert repo.exists(id=EnrollmentId("not-found")) is False

    def test_get(self, repo):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        repo.add(enrollment)

        loaded = repo.get_by_id(enrollment.id)
        assert loaded is not None
        assert loaded.id == enrollment.id

    def test_full_lifecycle_persistence(self, repo, session):
        enrollment = Enrollment.create(
            subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1",
            student_id="s1", group_id="g1", level_code="LVL-1",
        )
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        loaded = repo.get_by_id(enrollment.id)
        assert loaded is not None
        loaded.activate()
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        loaded2 = repo.get_by_id(enrollment.id)
        assert loaded2 is not None
        loaded2.complete()
        loaded2.pull_events()
        repo.update(loaded2)
        session.flush()

        reloaded = repo.get_by_id(enrollment.id)
        assert reloaded is not None
        assert reloaded.status == "COMPLETED"
        assert reloaded.version == 3

    def test_multiple_concurrent_enrollments_same_student(self, repo):
        e1 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g1", level_code="LVL-1")
        e1.pull_events()
        e2 = Enrollment.create(subject_id="subj-1", program_id="prog-1", level_id="lvl-1", tenant_id="tenant-1", student_id="s1", group_id="g2", level_code="LVL-2")
        e2.pull_events()
        repo.add(e1)
        repo.add(e2)

        result = repo.list_by_student("s1")
        assert len(result) == 2
