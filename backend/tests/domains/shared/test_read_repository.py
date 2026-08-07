from __future__ import annotations

from abc import ABC
from typing import ClassVar, Generic

import pytest

from app.domains.admission.entities.admission_note import AdmissionNote
from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.identifiers import (
    AdmissionNoteId,
    AdmissionRequestId,
)
from app.domains.admission.repositories.admission_note_repository import (
    AdmissionNoteRepository,
)
from app.domains.admission.repositories.admission_request_repository import (
    AdmissionRequestRepository,
)
from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.identifiers import AssessmentId
from app.domains.assessment.repositories.assessment_repository import (
    AssessmentRepository,
)
from app.domains.attendance.entities.attendance_record import AttendanceRecord
from app.domains.attendance.entities.learning_session import LearningSession
from app.domains.attendance.identifiers import (
    AttendanceRecordId,
    LearningSessionId,
)
from app.domains.attendance.repositories.attendance_record_repository import (
    AttendanceRecordRepository,
)
from app.domains.attendance.repositories.learning_session_repository import (
    LearningSessionRepository,
)
from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.repositories.enrollment_repository import (
    EnrollmentRepository,
)
from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.entities.payment import Payment
from app.domains.finance.identifiers import (
    FinancialContractId,
    InvoiceId,
    PaymentId,
)
from app.domains.finance.repositories.financial_contract_repository import (
    FinancialContractRepository,
)
from app.domains.finance.repositories.invoice_repository import (
    InvoiceRepository,
)
from app.domains.finance.repositories.payment_repository import (
    PaymentRepository,
)
from app.domains.program.entities.level import Level
from app.domains.program.entities.program import Program
from app.domains.program.identifiers import LevelId
from app.domains.program.repositories.level_repository import LevelRepository
from app.domains.program.repositories.program_repository import ProgramRepository
from app.domains.scheduling.entities.schedule import Schedule
from app.domains.scheduling.repositories.schedule_repository import ScheduleRepository
from app.domains.subject.entities.subject import Subject
from app.domains.subject.identifiers import SubjectId
from app.domains.subject.repositories.subject_repository import (
    SubjectRepository,
)
from app.domains.student.entities.student import Student
from app.domains.student.identifiers import StudentId
from app.domains.student.repositories.student_repository import (
    StudentRepository,
)
from app.domains.academic_year.entities.academic_year import AcademicYear
from app.domains.academic_year.identifiers import AcademicYearId
from app.domains.academic_year.repositories import AcademicYearRepository
from app.domains.classes.entities.classes import Class
from app.domains.classes.identifiers import ClassId
from app.domains.classes.repositories.class_repository import (
    ClassRepository,
)
from app.domains.shared.identifier import EnrollmentId, ProgramId
from app.domains.shared.read_repository import IReadRepository
from app.domains.teaching.entities.lesson import Lesson
from app.domains.teaching.repositories.lesson_repository import LessonRepository
from app.domains.workflow.entities.workflow_definition import WorkflowDefinition
from app.domains.workflow.entities.workflow_execution import WorkflowExecution
from app.domains.workflow.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)
from app.domains.workflow.repositories.workflow_repository import WorkflowRepository


class TestInterfaceDefinition:
    def test_is_abstract(self):
        with pytest.raises(TypeError):
            IReadRepository()  # type: ignore[abstract]

    def test_is_generic(self):
        assert issubclass(IReadRepository, Generic)

    def test_is_abc(self):
        assert issubclass(IReadRepository, ABC)

    def test_cannot_instantiate_directly(self):
        with pytest.raises(TypeError):
            IReadRepository[int, int]()  # type: ignore[abstract]


class TestAbstractMethodsEnforced:
    def test_missing_get_by_id_raises(self):
        with pytest.raises(TypeError):

            class BadRepo(IReadRepository[int, int]):
                def exists_by_id(self, id: int) -> bool:
                    return False

            BadRepo()  # type: ignore[abstract]

    def test_missing_exists_by_id_raises(self):
        with pytest.raises(TypeError):

            class BadRepo(IReadRepository[int, int]):
                def get_by_id(self, id: int) -> int | None:
                    return None

            BadRepo()  # type: ignore[abstract]

    def test_both_missing_raises(self):
        with pytest.raises(TypeError):

            class BadRepo(IReadRepository[int, int]):
                pass

            BadRepo()  # type: ignore[abstract]


class TestConcreteImplementation:
    def test_implements_both_methods(self):
        class IntRepo(IReadRepository[int, int]):
            def get_by_id(self, id: int) -> int | None:
                return id * 2 if id > 0 else None

            def exists_by_id(self, id: int) -> bool:
                return id > 0

        repo = IntRepo()
        assert repo.get_by_id(5) == 10
        assert repo.get_by_id(0) is None
        assert repo.exists_by_id(5) is True
        assert repo.exists_by_id(0) is False

    def test_get_by_id_returns_none_when_not_found(self):
        class StringRepo(IReadRepository[str, str]):
            _store: ClassVar[dict[str, str]] = {}

            def get_by_id(self, id: str) -> str | None:
                return self._store.get(id)

            def exists_by_id(self, id: str) -> bool:
                return id in self._store

        repo = StringRepo()
        assert repo.get_by_id("missing") is None
        assert repo.exists_by_id("missing") is False

    def test_get_by_id_returns_value_when_found(self):
        class StringRepo(IReadRepository[str, str]):
            _store: ClassVar[dict[str, str]] = {"a": "alpha", "b": "beta"}

            def get_by_id(self, id: str) -> str | None:
                return self._store.get(id)

            def exists_by_id(self, id: str) -> bool:
                return id in self._store

        repo = StringRepo()
        assert repo.get_by_id("a") == "alpha"
        assert repo.get_by_id("b") == "beta"
        assert repo.exists_by_id("a") is True
        assert repo.exists_by_id("b") is True


class TestGenericTyping:
    def test_works_with_int_ids(self):
        class IntRepo(IReadRepository[str, int]):
            def get_by_id(self, id: int) -> str | None:
                return {1: "one", 2: "two"}.get(id)

            def exists_by_id(self, id: int) -> bool:
                return id in (1, 2)

        repo = IntRepo()
        assert repo.get_by_id(1) == "one"
        assert repo.get_by_id(3) is None
        assert repo.exists_by_id(2) is True

    def test_works_with_identifier_ids(self):
        class EnrollmentRepo(IReadRepository[str, EnrollmentId]):
            _store: ClassVar[dict[str, str]] = {}

            def get_by_id(self, id: EnrollmentId) -> str | None:
                return self._store.get(str(id))

            def exists_by_id(self, id: EnrollmentId) -> bool:
                return str(id) in self._store

        repo = EnrollmentRepo()
        eid = EnrollmentId("abc-123")
        assert repo.get_by_id(eid) is None
        assert repo.exists_by_id(eid) is False

    def test_works_with_object_aggregates(self):
        class FakeAggregate:
            def __init__(self, oid: str, name: str) -> None:
                self.oid = oid
                self.name = name

        class ObjectRepo(IReadRepository[FakeAggregate, str]):
            _store: ClassVar[dict[str, FakeAggregate]] = {
                "x1": FakeAggregate("x1", "Item X"),
            }

            def get_by_id(self, id: str) -> FakeAggregate | None:
                return self._store.get(id)

            def exists_by_id(self, id: str) -> bool:
                return id in self._store

        repo = ObjectRepo()
        result = repo.get_by_id("x1")
        assert result is not None
        assert result.name == "Item X"
        assert repo.get_by_id("missing") is None
        assert repo.exists_by_id("x1") is True
        assert repo.exists_by_id("missing") is False


class TestReturnTypes:
    def test_get_by_id_returns_none_or_t(self):
        class Repo(IReadRepository[str, str]):
            def get_by_id(self, id: str) -> str | None:
                return "found" if id == "x" else None

            def exists_by_id(self, id: str) -> bool:
                return id == "x"

        repo = Repo()
        result = repo.get_by_id("x")
        assert result == "found"
        assert repo.get_by_id("y") is None

    def test_exists_by_id_returns_bool(self):
        class Repo(IReadRepository[str, str]):
            def get_by_id(self, id: str) -> str | None:
                return "x" if id == "x" else None

            def exists_by_id(self, id: str) -> bool:
                return id == "x"

        repo = Repo()
        assert repo.exists_by_id("x") is True
        assert repo.exists_by_id("y") is False
        assert isinstance(repo.exists_by_id("x"), bool)


class TestFrameworkIndependence:
    def test_module_does_not_import_sqlalchemy(self):
        import inspect

        import app.domains.shared.read_repository as mod

        source = inspect.getsource(mod)
        assert "sqlalchemy" not in source.lower(), (
            "IReadRepository module should not import or reference SQLAlchemy"
        )

    def test_module_does_not_import_fastapi(self):
        import inspect

        import app.domains.shared.read_repository as mod

        source = inspect.getsource(mod)
        assert "fastapi" not in source.lower(), (
            "IReadRepository module should not import or reference FastAPI"
        )


class TestImportExport:
    def test_import_from_shared_kernel(self):
        from app.domains.shared import IReadRepository

        assert IReadRepository is not None

    def test_exported_in_all(self):
        from app.domains.shared import __all__

        assert "IReadRepository" in __all__


class TestSubclassCompat:
    def test_double_generic_works(self):
        class DoubleRepo(IReadRepository[str, str]):
            def get_by_id(self, id: str) -> str | None:
                return id * 2

            def exists_by_id(self, id: str) -> bool:
                return bool(id)

        repo = DoubleRepo()
        assert repo.get_by_id("ab") == "abab"
        assert repo.exists_by_id("x") is True
        assert repo.exists_by_id("") is False

    def test_preserves_type_info(self):
        orig = IReadRepository[str, int]
        assert getattr(orig, "__origin__", None) is IReadRepository


REPOSITORY_CONTRACTS = [
    # BCMP-012 (ADR-039 §8): production-anchored Classes repository
    # contract — 1:1 with the live ``classes`` table (additive
    # tenant_id/version; pre-existing unique
    # ``uq_class_code_per_school`` — R-01/R-5).
    ("class", ClassRepository, Class, ClassId),
    # BCMP-011 (ADR-038 §9): production-anchored Academic Years
    # repository contract — 1:1 with the live ``academic_years`` table
    # (additive tenant_id/version; pre-existing unique
    # (school_id, name) — R-5/R-2).
    (
        "academic_year",
        AcademicYearRepository,
        AcademicYear,
        AcademicYearId,
    ),
    # BCMP-010 (ADR-037 §9): production-anchored Students repository
    # contract — 1:1 with the live ``students`` table (additive
    # tenant_id/version; unique (school_id, student_code) — R-5/R-2).
    ("student", StudentRepository, Student, StudentId),
    # BCMP-009 (ADR-036 §9): production-anchored Subjects repository
    # contract — 1:1 with the live ``subjects`` table (additive
    # tenant_id/version).
    ("subject", SubjectRepository, Subject, SubjectId),
    # BCMP-008 (ADR-035 §9): production-anchored Finance repository
    # contracts — island rows (billing_account/cash_session) retired with
    # the island (ADR-035 §13).
    ("financial_contract", FinancialContractRepository, FinancialContract, FinancialContractId),
    ("invoice", InvoiceRepository, Invoice, InvoiceId),
    ("payment", PaymentRepository, Payment, PaymentId),
    # BCMP-007A F-2 closure (ADR-034 §14): production-anchored
    # AssessmentRepository contract re-added after the island retirement
    # (BCMP-003/004/005/006 precedent).
    ("assessment", AssessmentRepository, Assessment, AssessmentId),
    ("admission_request", AdmissionRequestRepository, AdmissionRequest, AdmissionRequestId),
    ("admission_note", AdmissionNoteRepository, AdmissionNote, AdmissionNoteId),
    (
        "attendance_record",
        AttendanceRecordRepository,
        AttendanceRecord,
        AttendanceRecordId,
    ),
    (
        "learning_session",
        LearningSessionRepository,
        LearningSession,
        LearningSessionId,
    ),
    ("enrollment", EnrollmentRepository, Enrollment, EnrollmentId),
    ("schedule", ScheduleRepository, Schedule, str),
    ("lesson", LessonRepository, Lesson, str),
    ("program", ProgramRepository, Program, ProgramId),
    ("level", LevelRepository, Level, LevelId),
    ("workflow", WorkflowRepository, WorkflowDefinition, str),
    ("workflow_execution", WorkflowExecutionRepository, WorkflowExecution, str),
]


@pytest.mark.parametrize("label,repo_class,aggregate_type,id_type", REPOSITORY_CONTRACTS)
class TestDomainRepositoryContracts:
    def test_implements_i_read_repository(
        self, label, repo_class, aggregate_type, id_type
    ):
        assert issubclass(repo_class, IReadRepository)

    def test_parameterized_with_aggregate_and_id(
        self, label, repo_class, aggregate_type, id_type
    ):
        bases = getattr(repo_class, "__orig_bases__", ())
        assert IReadRepository[aggregate_type, id_type] in bases

    def test_declares_get_by_id_abstract(
        self, label, repo_class, aggregate_type, id_type
    ):
        assert "get_by_id" in repo_class.__abstractmethods__

    def test_declares_exists_by_id_abstract(
        self, label, repo_class, aggregate_type, id_type
    ):
        assert "exists_by_id" in repo_class.__abstractmethods__
