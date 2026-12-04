from dataclasses import dataclass
from typing import Any

from app.application.command import Command
from app.domains.program.identifiers import CurriculumId, LevelId, ScopeId
from app.domains.shared.identifier import ProgramId


@dataclass(frozen=True)
class CreateProgramCommand(Command):
    tenant_id: str
    code: str
    name: str
    description: str | None = None
    display_order: int = 1
    is_active: bool = True
    # ACT-23: defaulted false, so an omitted field means "no placement
    # requirement" rather than an unset one. There is no
    # ``SetPlacementRequirement`` command — ADR-033 §20.8's released command
    # list is Admission's three and contains no Program command, and a boolean
    # detail is edited through the existing PUT surface (§20.9).
    requires_placement_test: bool = False
    # R-2.2: defaulted ``None`` — an omitted field means "Subject not recorded",
    # never a guessed one. No ``AssignProgramSubject`` command either: the
    # reference is a detail on the existing create/PUT surface, on the same
    # reasoning as the flag above.
    subject_id: str | None = None


@dataclass(frozen=True)
class UpdateProgramCommand(Command):
    program_id: ProgramId
    changes: dict[str, Any]


@dataclass(frozen=True)
class DeleteProgramCommand(Command):
    program_id: ProgramId


@dataclass(frozen=True)
class CreateCurriculumCommand(Command):
    tenant_id: str
    program_id: str
    code: str
    name: str
    description: str | None = None
    display_order: int = 1
    is_active: bool = True


@dataclass(frozen=True)
class UpdateCurriculumCommand(Command):
    curriculum_id: CurriculumId
    changes: dict[str, Any]


@dataclass(frozen=True)
class DeleteCurriculumCommand(Command):
    curriculum_id: CurriculumId


@dataclass(frozen=True)
class CreateLevelCommand(Command):
    tenant_id: str
    curriculum_id: str
    code: str
    name: str
    description: str | None = None
    display_order: int = 1
    is_active: bool = True


@dataclass(frozen=True)
class UpdateLevelCommand(Command):
    level_id: LevelId
    changes: dict[str, Any]


@dataclass(frozen=True)
class DeleteLevelCommand(Command):
    level_id: LevelId


@dataclass(frozen=True)
class CreateScopeCommand(Command):
    tenant_id: str
    level_id: str
    code: str
    name: str
    description: str | None = None
    display_order: int = 1
    is_active: bool = True


@dataclass(frozen=True)
class UpdateScopeCommand(Command):
    scope_id: ScopeId
    changes: dict[str, Any]


@dataclass(frozen=True)
class DeleteScopeCommand(Command):
    scope_id: ScopeId
