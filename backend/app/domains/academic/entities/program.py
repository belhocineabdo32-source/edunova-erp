from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.domains.academic.events.level_created import LevelCreated
from app.domains.academic.events.program_archived import ProgramArchived
from app.domains.academic.events.program_created import ProgramCreated
from app.domains.academic.exceptions.invalid_level_sequence import (
    InvalidLevelSequenceError,
)
from app.domains.academic.value_objects.program_code import ProgramCode

if TYPE_CHECKING:
    from app.domains.academic.entities.level import Level
    from app.domains.academic.policies.placement_policy import PlacementPolicy
    from app.domains.academic.policies.promotion_policy import PromotionPolicy


@dataclass
class Program:
    id: str
    code: ProgramCode
    name: str
    levels: list["Level"] = field(default_factory=list)
    promotion_policy: "PromotionPolicy | None" = None
    placement_policy: "PlacementPolicy | None" = None
    is_archived: bool = False
    events: list[ProgramCreated | ProgramArchived | LevelCreated] = field(
        default_factory=list
    )

    def add_level(self, level: "Level") -> None:
        if self.is_archived:
            raise InvalidLevelSequenceError("Cannot add level to an archived program")
        if any(l.sequence_number == level.sequence_number for l in self.levels):
            raise InvalidLevelSequenceError(
                f"Level with sequence number {level.sequence_number} already exists"
            )
        level.program_id = self.id
        self.levels.append(level)
        code_str = str(level.code) if level.code else ""
        self.events.append(
            LevelCreated(
                level_id=str(level.id),
                program_id=self.id,
                code=code_str,
                sequence_number=level.sequence_number,
            )
        )

    def archive(self) -> None:
        self.is_archived = True
        self.events.append(ProgramArchived(program_id=self.id, code=str(self.code)))
