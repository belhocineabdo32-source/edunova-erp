from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.domains.academic.entities.level import Level
from app.domains.academic.policies.placement_policy import PlacementPolicy
from app.domains.academic.policies.promotion_policy import PromotionPolicy
from app.domains.academic.value_objects.program_code import ProgramCode


@dataclass
class Program:
    id: str
    school_id: str
    code: ProgramCode
    name: str
    description: str | None = None
    display_order: int = 1
    is_active: bool = True
    levels: list[Level] = field(default_factory=list)
    promotion_policy: PromotionPolicy | None = None
    placement_policy: PlacementPolicy | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    created_by: str | None = None
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_by: str | None = None

    def add_level(self, level: Level) -> None:
        if any(l.code == level.code for l in self.levels):
            raise ValueError(f"Level with code '{level.code}' already exists")
        self.levels.append(level)

    def remove_level(self, level_id: str) -> None:
        self.levels = [l for l in self.levels if l.id != level_id]

    def archive(self) -> None:
        self.is_active = False
