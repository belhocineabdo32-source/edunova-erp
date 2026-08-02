from decimal import Decimal
from uuid import uuid4

import pytest

from app.domains.academic.entities.assessment_plan import AssessmentPlan
from app.domains.academic.entities.book_package import BookPackage
from app.domains.academic.entities.level import Level
from app.domains.academic.entities.program import Program
from app.domains.academic.events import (
    AssessmentPlanAssigned,
    BookPackageAssigned,
    LevelCreated,
    LevelRemoved,
    ProgramArchived,
    ProgramCreated,
    ProgramRestored,
)
from app.domains.academic.exceptions import InvalidLevelSequenceError
from app.domains.academic.value_objects import ProgramCode
from app.domains.academic.value_objects.book_price import BookPrice
from app.domains.academic.value_objects.level_code import LevelCode
from app.domains.academic.value_objects.program_status import ProgramStatus

# ---------------------------------------------------------------------------
# Value Object Tests
# ---------------------------------------------------------------------------


class TestProgramCode:
    def test_creates_valid_code(self) -> None:
        code = ProgramCode(value="ENG")
        assert str(code) == "ENG"

    def test_rejects_empty_code(self) -> None:
        with pytest.raises(ValueError, match="must not be empty"):
            ProgramCode(value="")

    def test_rejects_long_code(self) -> None:
        with pytest.raises(ValueError, match="must not exceed 20"):
            ProgramCode(value="A" * 21)

    def test_equality(self) -> None:
        assert ProgramCode(value="ENG") == ProgramCode(value="ENG")
        assert ProgramCode(value="ENG") != ProgramCode(value="FR")


class TestLevelCode:
    def test_creates_valid_code(self) -> None:
        code = LevelCode(value="A1.1")
        assert str(code) == "A1.1"

    def test_rejects_empty_code(self) -> None:
        with pytest.raises(ValueError, match="must not be empty"):
            LevelCode(value="")

    def test_rejects_long_code(self) -> None:
        with pytest.raises(ValueError, match="must not exceed 10"):
            LevelCode(value="A" * 11)


class TestBookPrice:
    def test_creates_valid_price(self) -> None:
        price = BookPrice(amount=Decimal("1500.00"))
        assert str(price) == "1500.00 DZD"

    def test_rejects_negative(self) -> None:
        with pytest.raises(ValueError, match="must not be negative"):
            BookPrice(amount=Decimal(-1))

    def test_rejects_excessive(self) -> None:
        with pytest.raises(ValueError, match="must not exceed"):
            BookPrice(amount=Decimal(1_000_001))

    def test_currency_defaults_to_dzd(self) -> None:
        price = BookPrice(amount=Decimal(500))
        assert price.currency == "DZD"


class TestProgramStatus:
    def test_draft_to_active(self) -> None:
        assert ProgramStatus.can_transition_to("DRAFT", "ACTIVE")

    def test_active_to_archived(self) -> None:
        assert ProgramStatus.can_transition_to("ACTIVE", "ARCHIVED")

    def test_archived_to_active(self) -> None:
        assert ProgramStatus.can_transition_to("ARCHIVED", "ACTIVE")

    def test_draft_to_archived(self) -> None:
        assert not ProgramStatus.can_transition_to("DRAFT", "ARCHIVED")

    def test_active_to_draft(self) -> None:
        assert not ProgramStatus.can_transition_to("ACTIVE", "DRAFT")


# ---------------------------------------------------------------------------
# Aggregate Root Tests — Program
# ---------------------------------------------------------------------------


class TestProgramCreation:
    def test_create_program(self) -> None:
        code = ProgramCode(value="ENG")
        program = Program.create(code=code, name="English")
        assert program.code == code
        assert program.name == "English"
        assert program.status == ProgramStatus.DRAFT
        assert len(program.levels) == 0

    def test_create_emits_program_created_event(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        events = program.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, ProgramCreated)
        assert event.code == "ENG"
        assert event.name == "English"

    def test_create_with_custom_id(self) -> None:
        program = Program.create(
            ProgramCode(value="FR"), "French", program_id="custom-id"
        )
        assert program.id == "custom-id"


class TestProgramAddLevel:
    def test_add_level(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), code=LevelCode(value="A1"), sequence_number=1, name="Beginner")
        program.add_level(level)
        assert len(program.levels) == 1
        assert program.levels[0].sequence_number == 1

    def test_add_level_sets_program_id(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        assert level.program_id == program.id

    def test_add_level_emits_level_created_event(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        program.pull_events()  # discard ProgramCreated
        level = Level(id=uuid4(), code=LevelCode(value="A1"), sequence_number=1)
        program.add_level(level)
        events = program.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], LevelCreated)
        assert events[0].sequence_number == 1

    def test_rejects_duplicate_sequence_number(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        program.add_level(Level(id=uuid4(), sequence_number=1))
        with pytest.raises(InvalidLevelSequenceError, match="already exists"):
            program.add_level(Level(id=uuid4(), sequence_number=1))

    def test_rejects_add_level_to_archived(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        program.archive()
        with pytest.raises(InvalidLevelSequenceError, match="archived"):
            program.add_level(Level(id=uuid4(), sequence_number=2))


class TestProgramRemoveLevel:
    def test_remove_level(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        level_id = str(level.id)
        program.remove_level(level_id)
        assert len(program.levels) == 0

    def test_remove_level_emits_level_removed_event(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), code=LevelCode(value="A1"), sequence_number=1)
        program.add_level(level)
        program.activate()
        program.pull_events()
        program.remove_level(str(level.id))
        events = program.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], LevelRemoved)

    def test_rejects_remove_nonexistent_level(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        with pytest.raises(InvalidLevelSequenceError, match="not found"):
            program.remove_level("nonexistent")

    def test_rejects_remove_from_archived(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        program.archive()
        with pytest.raises(InvalidLevelSequenceError, match="archived"):
            program.remove_level("any")


class TestProgramLifecycle:
    def _make_ready(self, program: Program) -> None:
        program.add_level(Level(id=uuid4(), sequence_number=1))

    def test_activate(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        self._make_ready(program)
        program.activate()
        assert program.status == ProgramStatus.ACTIVE

    def test_activate_from_active_is_noop(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        self._make_ready(program)
        program.activate()
        program.activate()  # should not raise
        assert program.status == ProgramStatus.ACTIVE

    def test_archive(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        self._make_ready(program)
        program.activate()
        program.archive()
        assert program.status == ProgramStatus.ARCHIVED

    def test_archive_emits_event(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        self._make_ready(program)
        program.activate()
        program.pull_events()
        program.archive()
        events = program.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], ProgramArchived)

    def test_restore(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        self._make_ready(program)
        program.activate()
        program.archive()
        program.restore()
        assert program.status == ProgramStatus.ACTIVE

    def test_restore_emits_event(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        self._make_ready(program)
        program.activate()
        program.archive()
        program.pull_events()
        program.restore()
        events = program.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], ProgramRestored)

    def test_cannot_archive_from_draft(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        with pytest.raises(InvalidLevelSequenceError):
            program.archive()

    def test_cannot_restore_from_active(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        self._make_ready(program)
        program.activate()
        with pytest.raises(InvalidLevelSequenceError):
            program.restore()


class TestProgramAssignBookPackage:
    def test_assign_book_package_to_level(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        package = BookPackage(id=uuid4(), name="Book 1", price=BookPrice(amount=Decimal(500)))
        program.pull_events()
        program.assign_book_package_to_level(str(level.id), package)
        assert level.book_package == package

    def test_assign_book_package_emits_event(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        package = BookPackage(id=uuid4(), name="Book 1", price=BookPrice(amount=Decimal(500)))
        program.pull_events()
        program.assign_book_package_to_level(str(level.id), package)
        events = program.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], BookPackageAssigned)

    def test_rejects_assign_to_missing_level(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        package = BookPackage(id=uuid4(), name="Book 1")
        with pytest.raises(InvalidLevelSequenceError, match="not found"):
            program.assign_book_package_to_level("missing", package)

    def test_rejects_assign_to_archived(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        program.archive()
        package = BookPackage(id=uuid4(), name="Book 1")
        with pytest.raises(InvalidLevelSequenceError, match="archived"):
            program.assign_book_package_to_level(str(level.id), package)

    def test_assign_assessment_plan_to_level(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        plan = AssessmentPlan(id=uuid4(), name="Unit Tests")
        program.pull_events()
        program.assign_assessment_plan_to_level(str(level.id), plan)
        assert level.assessment_plan == plan

    def test_assign_assessment_plan_emits_event(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        plan = AssessmentPlan(id=uuid4(), name="Unit Tests")
        program.pull_events()
        program.assign_assessment_plan_to_level(str(level.id), plan)
        events = program.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AssessmentPlanAssigned)


# ---------------------------------------------------------------------------
# Invariant Tests
# ---------------------------------------------------------------------------


class TestInvariants:
    def test_level_belongs_to_one_program(self) -> None:
        code = ProgramCode(value="ENG")
        program = Program.create(code=code, name="English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        assert level.program_id == program.id

    def test_archived_program_cannot_be_modified(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        program.archive()
        with pytest.raises(InvalidLevelSequenceError):
            program.add_level(Level(id=uuid4(), sequence_number=2))

    def test_archived_program_cannot_assign_book(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        program.archive()
        package = BookPackage(id=uuid4(), name="Book 1")
        with pytest.raises(InvalidLevelSequenceError, match="archived"):
            program.assign_book_package_to_level(str(level.id), package)


# ---------------------------------------------------------------------------
# Event Collection Tests
# ---------------------------------------------------------------------------


class TestEventCollection:
    def test_pull_events_clears_list(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        program.pull_events()
        assert len(program.pull_events()) == 0

    def test_multiple_events_collected(self) -> None:
        program = Program.create(ProgramCode(value="ENG"), "English")
        level = Level(id=uuid4(), sequence_number=1)
        program.add_level(level)
        program.activate()
        program.pull_events()
        level2 = Level(id=uuid4(), sequence_number=2)
        program.add_level(level2)
        level3 = Level(id=uuid4(), sequence_number=3)
        program.add_level(level3)
        events = program.pull_events()
        assert len(events) == 2
        assert all(isinstance(e, LevelCreated) for e in events)
