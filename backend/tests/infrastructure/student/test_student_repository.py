"""BCMP-010 (Students BC) — infrastructure tests (ADR-037 §8/§9).

Covers: the additive core-table schema (tenant_id + version + unique
``uq_students_school_id_student_code`` — R-5/R-2), the tenant-scoped
repository (reads/writes filtered by tenant; unscoped writes refused),
optimistic locking (stale UPDATE -> ConflictError), the student_code
uniqueness probe (R-2), the deactivate-guard (count_references —
non-terminal enrollments + ANY admission request + ANY assessment
roster row, ADR-037 R-3), and the zero-translation mapper (school_id ==
tenant_id on every write; status/gender PG name-tokens verbatim — R-8).
"""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.domains.shared.exceptions import ConflictError
from app.domains.student.entities.student import (
    Gender,
    Student,
    StudentStatus,
)
from app.infrastructure.persistence.student.student_repository import (
    SqlAlchemyStudentRepository,
)


class TestRepositoryReads:
    def test_add_and_get_roundtrip(self, session, seed) -> None:
        student = seed()
        assert student is not None
        assert student.student_code == "STU-0001"
        assert student.status is StudentStatus.ACTIVE
        assert student.version == 1
        assert student.tenant_id == "school-1"
        assert student.gender is Gender.FEMALE

    def test_row_writes_both_tenant_columns(self, session, seed) -> None:
        student = seed()
        row = (
            session.execute(
                text(
                    "SELECT school_id, tenant_id, version, status, gender "
                    "FROM students WHERE id = :id"
                ),
                {"id": str(student.id)},
            )
            .mappings()
            .one()
        )
        # ADR-027 zero-translation mirror — school_id IS tenant_id.
        assert row["school_id"] == "school-1"
        assert row["tenant_id"] == "school-1"
        assert row["version"] == 1
        # R-8 — PG enum values verbatim (member names, no casing
        # translation at storage).
        assert row["status"] == "ACTIVE"
        assert row["gender"] == "FEMALE"

    def test_find_by_student_code(self, session, seed) -> None:
        seed(student_code="STU-0001")
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        assert repo.find_by_student_code("school-1", "STU-0001") is not None
        assert repo.find_by_student_code("school-1", "STU-9999") is None
        assert repo.find_by_student_code("school-2", "STU-0001") is None

    def test_unique_student_code_per_school(self, session, seed) -> None:
        seed(student_code="STU-0001")
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        dup = Student.create(
            tenant_id="school-1",
            student_code="STU-0001",
            first_name="X",
            last_name="Y",
            gender=Gender.MALE,
        )
        with pytest.raises(IntegrityError):
            repo.add(dup)
            session.commit()

    def test_same_code_other_tenant_allowed(self, session, seed) -> None:
        seed(student_code="STU-0001")
        seed(tenant_id="school-2", student_code="STU-0001")
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        assert repo.find_by_student_code("school-1", "STU-0001") is not None

    def test_list_by_tenant_isolates(self, session, seed) -> None:
        seed(student_code="STU-0001")
        seed(tenant_id="school-2", student_code="STU-0002")
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        codes = {s.student_code for s in repo.list_by_tenant("school-1")}
        assert codes == {"STU-0001"}
        codes_b = {s.student_code for s in repo.list_by_tenant("school-2")}
        assert codes_b == {"STU-0002"}

    def test_tenant_scoped_get_never_leaks(self, session, seed) -> None:
        student = seed()
        repo_a = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        repo_b = SqlAlchemyStudentRepository(session, tenant_id="school-2")
        assert repo_a.get_by_id(student.id) is not None
        assert repo_b.get_by_id(student.id) is None


class TestOptimisticLocking:
    def test_stale_update_raises_conflict(self, session, seed) -> None:
        student = seed()
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        session.execute(
            text("UPDATE students SET version = 99 WHERE id = :id"),
            {"id": str(student.id)},
        )
        session.commit()
        student.update(first_name="Augusta")
        with pytest.raises(ConflictError):
            repo.update(student)

    def test_successful_update_advances_base_version(
        self, session, seed
    ) -> None:
        student = seed()
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        student.update(first_name="Augusta")
        repo.update(student)
        session.commit()
        reloaded = repo.get_by_id(student.id)
        assert reloaded.first_name == "Augusta"
        assert reloaded.version == 2
        reloaded.update(phone="+2-123")
        repo.update(reloaded)
        session.commit()
        final = repo.get_by_id(student.id)
        assert final.phone == "+2-123"
        assert final.version == 3


class TestUnscopedWritesRefused:
    def test_add_requires_tenant(self, session) -> None:
        repo = SqlAlchemyStudentRepository(session)
        student = Student.create(
            tenant_id="school-1",
            student_code="STU-0001",
            first_name="Ada",
            last_name="Lovelace",
            gender=Gender.FEMALE,
        )
        with pytest.raises(ValueError):
            repo.add(student)

    def test_update_requires_tenant(self, session, seed) -> None:
        student = seed()
        repo = SqlAlchemyStudentRepository(session)
        with pytest.raises(ValueError):
            repo.update(student)


_ADMISSION_INSERT = (
    "INSERT INTO admission_requests (id, tenant_id, first_name, last_name, "
    "program_id, level_id, student_id, status, version, created_at, "
    "updated_at) VALUES ('adm-1', 'school-1', 'First', 'Last', 'prog-1', "
    "'lvl-1', :sid, 'NEW', 1, '2026-01-01', '2026-01-01')"
)

_ASSESSMENT_INSERT = (
    "INSERT INTO assessment_results (id, tenant_id, assessment_id, "
    "student_id) VALUES ('res-1', 'school-1', 'asm-1', :sid)"
)


class TestDeactivateGuardProbe:
    def test_no_references_allows_deactivate(self, session, seed) -> None:
        student = seed()
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        assert (
            repo.count_references("school-1", str(student.id)) == 0
        )

    def test_non_terminal_enrollment_counts(self, session, seed) -> None:
        student = seed()
        session.execute(
            text(
                "INSERT INTO enrollments (id, school_id, tenant_id, "
                "student_id, subject_id, program_id, level_id, level_code, "
                "level_name, status, version, created_at, updated_at) "
                "VALUES ('enr-live', 'school-1', 'school-1', :sid, "
                "'subj-1', 'prog-1', 'lvl-1', 'L1', 'Level One', 'ACTIVE', "
                "1, '2026-01-01', '2026-01-01')"
            ),
            {"sid": str(student.id)},
        )
        session.commit()
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(student.id)) == 1

    def test_terminal_enrollment_does_not_count(self, session, seed) -> None:
        student = seed()
        session.execute(
            text(
                "INSERT INTO enrollments (id, school_id, tenant_id, "
                "student_id, subject_id, program_id, level_id, level_code, "
                "level_name, status, version, created_at, updated_at) "
                "VALUES ('enr-done', 'school-1', 'school-1', :sid, "
                "'subj-1', 'prog-1', 'lvl-1', 'L1', 'Level One', "
                "'COMPLETED', 1, '2026-01-01', '2026-01-01')"
            ),
            {"sid": str(student.id)},
        )
        session.commit()
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(student.id)) == 0

    def test_any_admission_request_counts(self, session, seed) -> None:
        student = seed()
        session.execute(
            text(_ADMISSION_INSERT),
            {"sid": str(student.id)},
        )
        session.commit()
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(student.id)) == 1

    def test_any_assessment_roster_row_counts(self, session, seed) -> None:
        student = seed()
        session.execute(
            text(_ASSESSMENT_INSERT),
            {"sid": str(student.id)},
        )
        session.commit()
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(student.id)) == 1

    def test_admission_and_assessment_sum(self, session, seed) -> None:
        student = seed()
        session.execute(text(_ADMISSION_INSERT), {"sid": str(student.id)})
        session.execute(text(_ASSESSMENT_INSERT), {"sid": str(student.id)})
        session.commit()
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(student.id)) == 2

    def test_other_tenant_references_do_not_count(self, session, seed) -> None:
        student = seed()
        session.execute(
            text(
                "INSERT INTO enrollments (id, school_id, tenant_id, "
                "student_id, subject_id, program_id, level_id, level_code, "
                "level_name, status, version, created_at, updated_at) "
                "VALUES ('enr-2', 'school-2', 'school-2', :sid, 'subj-1', "
                "'prog-1', 'lvl-1', 'L1', 'Level One', 'ACTIVE', 1, "
                "'2026-01-01', '2026-01-01')"
            ),
            {"sid": str(student.id)},
        )
        session.commit()
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(student.id)) == 0