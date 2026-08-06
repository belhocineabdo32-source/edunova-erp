"""BCMP-010 (Students BC) — application-layer tests (ADR-037 §5/§6).

Covers: the ratified command surface (CreateStudent / UpdateStudent),
the student_code uniqueness invariant (409 — R-2 dual enforcement),
the deactivate-guard (ADR-037 R-3 — live references from non-terminal
enrollments, admission requests, or assessment roster rows -> 409;
delete is replaced by guarded deactivation, ADR-037 R-1), the
reactivation edge (no guard), the inactive->inactive transition
rejection (400 — no status machine, ADR-037 §5), post-commit event
publication (StudentCreated/StudentUpdated/StudentDeactivated/
StudentActivated), tenant parity guards (cross-tenant reads/writes ->
404), and the ratified queries.
"""

from __future__ import annotations

from app.application.event_publisher import EventPublisher
from app.application.student.commands import (
    CreateStudentCommand,
    UpdateStudentCommand,
)
from app.application.student.handlers import (
    CreateStudentHandler,
    GetStudentByIdHandler,
    ListStudentsHandler,
    UpdateStudentHandler,
)
from app.application.student.queries import (
    GetStudentByIdQuery,
    ListStudentsQuery,
)
from app.domains.student.entities.student import Gender, Student, StudentStatus
from app.domains.student.events.student_activated import StudentActivated
from app.domains.student.events.student_created import StudentCreated
from app.domains.student.events.student_deactivated import StudentDeactivated
from app.domains.student.events.student_updated import StudentUpdated
from app.domains.student.identifiers import StudentId
from app.domains.student.repositories import StudentRepository

TENANT_A = "school-a"
TENANT_B = "school-b"


class _FakeStudentRepo(StudentRepository):
    """In-memory StudentRepository (application-test scope) — mirrors
    the certified SqlAlchemy semantics: tenant-scoped reads,
    student_code uniqueness, and the reference-count probe."""

    def __init__(self) -> None:
        self._rows: dict[str, Student] = {}
        self._references: dict[str, int] = {}
        self._scope: str | None = None

    def scoped(self, tenant_id: str) -> "_FakeStudentRepo":
        clone = _FakeStudentRepo()
        clone._rows = self._rows
        clone._references = self._references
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
        return self._references.get(student_id, 0)

    def add(self, student: Student) -> None:
        if self._scope is None:
            raise ValueError("add() requires a tenant_id")
        self._rows[str(student.id)] = student

    def update(self, student: Student) -> None:
        if self._scope is None:
            raise ValueError("update() requires a tenant_id")
        self._rows[str(student.id)] = student


class _FakeUoW:
    def __init__(self) -> None:
        self.commits = 0

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:  # pragma: no cover
        pass


class _FakePublisher(EventPublisher):
    def __init__(self) -> None:
        self.published: list = []

    def publish(self, event) -> None:
        self.published.append(event)

    def publish_many(self, events) -> None:
        self.published.extend(events)

    def subscribe(self, handler) -> None:
        pass


def _repo(tenant: str = TENANT_A) -> _FakeStudentRepo:
    return _FakeStudentRepo().scoped(tenant)


def _create_handler(repo, uow, publisher):
    return CreateStudentHandler(repo, uow, publisher)


def _update_handler(repo, uow, publisher):
    return UpdateStudentHandler(repo, uow, publisher)


def _seed_student(repo: _FakeStudentRepo, **kw) -> Student:
    student = Student.create(
        tenant_id=kw.pop("tenant_id", TENANT_A),
        student_code=kw.pop("student_code", "STU-0001"),
        first_name=kw.pop("first_name", "Ada"),
        last_name=kw.pop("last_name", "Lovelace"),
        gender=kw.pop("gender", Gender.FEMALE),
        **kw,
    )
    repo.add(student)
    student.pull_events()
    return student


class TestCreateStudent:
    def test_happy_path(self) -> None:
        repo = _repo()
        uow = _FakeUoW()
        publisher = _FakePublisher()
        result = _create_handler(repo, uow, publisher).handle(
            CreateStudentCommand(
                tenant_id=TENANT_A,
                student_code="STU-0042",
                first_name="Grace",
                last_name="Hopper",
                gender=Gender.FEMALE,
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.tenant_id == TENANT_A
        assert dto.student_code == "STU-0042"
        assert dto.status == "ACTIVE"
        assert uow.commits == 1
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], StudentCreated)
        assert publisher.published[0].tenant_id == TENANT_A

    def test_duplicate_student_code_is_conflict(self) -> None:
        repo = _repo()
        _seed_student(repo)
        result = _create_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            CreateStudentCommand(
                tenant_id=TENANT_A,
                student_code="STU-0001",
                first_name="X",
                last_name="Y",
                gender=Gender.MALE,
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_same_code_in_other_tenant_is_allowed(self) -> None:
        repo = _repo()
        _seed_student(repo)
        result = _create_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            CreateStudentCommand(
                tenant_id=TENANT_B,
                student_code="STU-0001",
                first_name="X",
                last_name="Y",
                gender=Gender.MALE,
            )
        )
        assert result.is_success


class TestUpdateStudent:
    def test_field_update_publishes_student_updated(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        uow = _FakeUoW()
        publisher = _FakePublisher()
        result = _update_handler(repo, uow, publisher).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                first_name="Augusta",
                guardian_phone="+2-555",
            )
        )
        assert result.is_success
        dto = result.unwrap()
        assert dto.first_name == "Augusta"
        assert dto.guardian_phone == "+2-555"
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], StudentUpdated)

    def test_update_duplicate_student_code_is_conflict(self) -> None:
        repo = _repo()
        _seed_student(repo, student_code="STU-0001")
        other = _seed_student(repo, student_code="STU-0002")
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(other.id),
                student_code="STU-0001",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_unchanged_student_code_is_allowed(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                student_code="STU-0001",
                first_name="Augusta",
            )
        )
        assert result.is_success

    def test_update_missing_student_is_not_found(self) -> None:
        repo = _repo()
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A, student_id="nope", first_name="X"
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_cross_tenant_update_is_not_found(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_B, student_id=str(student.id), first_name="X"
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestDeactivateGuard:
    def test_deactivate_happy_path(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        publisher = _FakePublisher()
        result = _update_handler(repo, _FakeUoW(), publisher).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                status="SUSPENDED",
            )
        )
        assert result.is_success
        assert result.unwrap().status == "SUSPENDED"
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], StudentDeactivated)
        assert publisher.published[0].status == "SUSPENDED"

    def test_deactivate_graduated(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                status="GRADUATED",
            )
        )
        assert result.is_success
        assert result.unwrap().status == "GRADUATED"

    def test_deactivate_guarded_when_referenced(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        repo._references[str(student.id)] = 3
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                status="SUSPENDED",
            )
        )
        assert result.is_failure
        error = result.error_or_none()
        assert error.code == "CONFLICT"
        assert "referenced" in error.message

    def test_reactivate_is_unrestrained_even_when_referenced(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        student.deactivate(StudentStatus.SUSPENDED)
        repo.update(student)
        student.pull_events()
        repo._references[str(student.id)] = 5
        publisher = _FakePublisher()
        result = _update_handler(repo, _FakeUoW(), publisher).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                status="ACTIVE",
            )
        )
        assert result.is_success
        assert result.unwrap().status == "ACTIVE"
        assert len(publisher.published) == 1
        assert isinstance(publisher.published[0], StudentActivated)

    def test_inactive_to_inactive_transition_rejected(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        student.deactivate(StudentStatus.SUSPENDED)
        repo.update(student)
        student.pull_events()
        result = _update_handler(repo, _FakeUoW(), _FakePublisher()).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                status="GRADUATED",
            )
        )
        assert result.is_failure
        error = result.error_or_none()
        assert error.code == "VALIDATION"
        assert "inactive" in error.message

    def test_deactivate_combined_with_field_edit_emits_both_events(
        self,
    ) -> None:
        repo = _repo()
        student = _seed_student(repo)
        publisher = _FakePublisher()
        result = _update_handler(repo, _FakeUoW(), publisher).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                first_name="Renamed",
                status="SUSPENDED",
            )
        )
        assert result.is_success
        assert result.unwrap().first_name == "Renamed"
        assert result.unwrap().status == "SUSPENDED"
        assert [type(e) for e in publisher.published] == [
            StudentUpdated,
            StudentDeactivated,
        ]

    def test_noop_status_emits_no_events(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        publisher = _FakePublisher()
        result = _update_handler(repo, _FakeUoW(), publisher).handle(
            UpdateStudentCommand(
                tenant_id=TENANT_A,
                student_id=str(student.id),
                status="ACTIVE",
            )
        )
        assert result.is_success
        assert result.unwrap().status == "ACTIVE"
        assert publisher.published == []


class TestQueries:
    def test_list_returns_tenant_students(self) -> None:
        repo = _repo()
        _seed_student(repo, student_code="STU-0001")
        _seed_student(repo, student_code="STU-0002")
        result = ListStudentsHandler(repo).handle(
            ListStudentsQuery(tenant_id=TENANT_A)
        )
        assert result.is_success
        assert {d.student_code for d in result.unwrap()} == {
            "STU-0001",
            "STU-0002",
        }

    def test_get_by_id_happy_path(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        result = GetStudentByIdHandler(repo).handle(
            GetStudentByIdQuery(tenant_id=TENANT_A, student_id=str(student.id))
        )
        assert result.is_success
        assert result.unwrap().student_code == "STU-0001"

    def test_get_by_id_missing_is_not_found(self) -> None:
        repo = _repo()
        result = GetStudentByIdHandler(repo).handle(
            GetStudentByIdQuery(tenant_id=TENANT_A, student_id="nope")
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_get_by_id_cross_tenant_is_not_found(self) -> None:
        repo = _repo()
        student = _seed_student(repo)
        result = GetStudentByIdHandler(repo).handle(
            GetStudentByIdQuery(tenant_id=TENANT_B, student_id=str(student.id))
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"