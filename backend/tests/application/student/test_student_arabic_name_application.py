"""GO — EXECUTE — Student Arabic Name Fields (2026-08-20) — application tests.

Verifies CreateStudent / UpdateStudent commands + handlers carry the
Arabic identity fields end-to-end through the DTO, that a Latin-only
create leaves Arabic None (never inferred), that updating Latin does not
populate Arabic (independent coexistence), and that the update stays
tenant-scoped (cross-tenant -> NOT_FOUND).
"""
from __future__ import annotations

from app.application.event_publisher import EventPublisher
from app.application.student.commands import (
    CreateStudentCommand,
    UpdateStudentCommand,
)
from app.application.student.handlers import (
    CreateStudentHandler,
    UpdateStudentHandler,
)
from app.domains.student.entities.student import Gender, Student
from app.domains.student.identifiers import StudentId
from app.domains.student.repositories import StudentRepository

TENANT_A = "school-a"
TENANT_B = "school-b"


class _FakeStudentRepo(StudentRepository):
    def __init__(self) -> None:
        self._rows: dict[str, Student] = {}
        self._scope: str | None = None

    def scoped(self, tenant_id: str) -> "_FakeStudentRepo":
        clone = _FakeStudentRepo()
        clone._rows = self._rows
        clone._scope = tenant_id
        return clone

    def get_by_id(self, id: StudentId):
        row = self._rows.get(str(id))
        if row is not None and row.tenant_id != self._scope:
            return None
        return row

    def exists_by_id(self, id: StudentId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str):
        return [s for s in self._rows.values() if s.tenant_id == tenant_id]

    def find_by_student_code(self, tenant_id: str, student_code: str):
        for s in self._rows.values():
            if s.tenant_id == tenant_id and s.student_code == student_code:
                return s
        return None

    def count_references(self, tenant_id: str, student_id: str) -> int:
        return 0

    def add(self, student: Student) -> None:
        if self._scope is None:
            raise ValueError("add() requires a tenant_id")
        self._rows[str(student.id)] = student

    def update(self, student: Student) -> None:
        if self._scope is None:
            raise ValueError("update() requires a tenant_id")
        self._rows[str(student.id)] = student


class _FakeUoW:
    def commit(self) -> None: ...
    def rollback(self) -> None: ...


class _FakePublisher(EventPublisher):
    def __init__(self) -> None:
        self.published: list = []

    def publish(self, event) -> None:
        self.published.append(event)

    def publish_many(self, events) -> None:
        self.published.extend(events)

    def subscribe(self, handler) -> None: ...


AR_FIRST = "محمد"
AR_LAST = "بن احمد"


class TestCreateArabic:
    def test_create_with_arabic(self) -> None:
        repo = _FakeStudentRepo().scoped(TENANT_A)
        publisher = _FakePublisher()
        result = CreateStudentHandler(repo, _FakeUoW(), publisher).handle(
            CreateStudentCommand(
                tenant_id=TENANT_A,
                student_code="STU-0001",
                first_name="Ada",
                last_name="Lovelace",
                gender=Gender.FEMALE,
                first_name_ar=AR_FIRST,
                last_name_ar=AR_LAST,
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.first_name_ar == AR_FIRST
        assert dto.last_name_ar == AR_LAST

    def test_create_latin_only_leaves_arabic_none(self) -> None:
        repo = _FakeStudentRepo().scoped(TENANT_A)
        publisher = _FakePublisher()
        result = CreateStudentHandler(repo, _FakeUoW(), publisher).handle(
            CreateStudentCommand(
                tenant_id=TENANT_A,
                student_code="STU-0001",
                first_name="Ada",
                last_name="Lovelace",
                gender=Gender.FEMALE,
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.first_name_ar is None
        assert dto.last_name_ar is None


class TestUpdateArabic:
    def _seed(self, repo: _FakeStudentRepo) -> Student:
        student = Student.create(
            tenant_id=TENANT_A,
            student_code="STU-0001",
            first_name="Ada",
            last_name="Lovelace",
            gender=Gender.FEMALE,
        )
        repo.add(student)
        student.pull_events()
        return student

    def test_update_arabic(self) -> None:
        repo = _FakeStudentRepo().scoped(TENANT_A)
        student = self._seed(repo)
        publisher = _FakePublisher()
        result = UpdateStudentHandler(repo, _FakeUoW(), publisher).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                first_name_ar=AR_FIRST,
                last_name_ar=AR_LAST,
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.first_name_ar == AR_FIRST
        assert dto.last_name_ar == AR_LAST
        assert dto.first_name == "Ada"  # Latin unchanged

    def test_update_latin_only_keeps_arabic_none(self) -> None:
        repo = _FakeStudentRepo().scoped(TENANT_A)
        student = self._seed(repo)
        publisher = _FakePublisher()
        result = UpdateStudentHandler(repo, _FakeUoW(), publisher).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                first_name="Augusta",
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.first_name == "Augusta"
        assert dto.first_name_ar is None  # not inferred from Latin
        assert dto.last_name_ar is None

    def test_update_arabic_is_tenant_scoped(self) -> None:
        repo = _FakeStudentRepo().scoped(TENANT_A)
        student = self._seed(repo)
        # Update on a DIFFERENT tenant must NOT find the student (404).
        publisher = _FakePublisher()
        result = UpdateStudentHandler(
            _FakeStudentRepo().scoped(TENANT_B), _FakeUoW(), publisher
        ).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_B,
                student_id=str(student.id),
                first_name_ar=AR_FIRST,
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
