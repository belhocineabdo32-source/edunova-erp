"""GO — EXECUTE — Student Arabic Name Fields (2026-08-20) — repository test.

Verifies the student table (with the new nullable Arabic columns) round-trips
Unicode Arabic names, that a Latin-only student keeps NULL Arabic (no
auto-generation / no rewrite of existing rows), and that updating Latin
does not populate Arabic. Uses the shared student conftest fixtures.
"""
from __future__ import annotations

from app.domains.student.entities.student import Gender, Student
from app.infrastructure.persistence.student.student_repository import (
    SqlAlchemyStudentRepository,
)

AR_FIRST = "محمد"
AR_LAST = "بن احمد"


class TestStudentArabicRepository:
    def test_roundtrip_arabic_names(self, session) -> None:
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        student = Student.create(
            tenant_id="school-1",
            student_code="STU-AR1",
            first_name="Ada",
            last_name="Lovelace",
            gender=Gender.FEMALE,
            first_name_ar=AR_FIRST,
            last_name_ar=AR_LAST,
        )
        repo.add(student)
        session.commit()
        reloaded = repo.get_by_id(student.id)
        assert reloaded.first_name_ar == AR_FIRST
        assert reloaded.last_name_ar == AR_LAST
        # Latin unchanged.
        assert reloaded.first_name == "Ada"

    def test_latin_only_keeps_arabic_null(self, session) -> None:
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        student = Student.create(
            tenant_id="school-1",
            student_code="STU-AR2",
            first_name="Ada",
            last_name="Lovelace",
            gender=Gender.FEMALE,
        )
        repo.add(student)
        session.commit()
        reloaded = repo.get_by_id(student.id)
        assert reloaded.first_name_ar is None
        assert reloaded.last_name_ar is None

    def test_update_latin_does_not_populate_arabic(self, session) -> None:
        repo = SqlAlchemyStudentRepository(session, tenant_id="school-1")
        student = Student.create(
            tenant_id="school-1",
            student_code="STU-AR3",
            first_name="Ada",
            last_name="Lovelace",
            gender=Gender.FEMALE,
        )
        repo.add(student)
        session.commit()
        # Reload (conftest seed parity) so the version guard matches the row.
        reloaded = repo.get_by_id(student.id)
        assert reloaded is not None
        reloaded.pull_events()
        reloaded.update(first_name="Augusta")
        repo.update(reloaded)
        session.commit()
        final = repo.get_by_id(student.id)
        assert final.first_name == "Augusta"
        assert final.first_name_ar is None
        assert final.last_name_ar is None
