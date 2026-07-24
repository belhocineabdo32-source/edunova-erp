from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.academic.entities.level import Level
from app.domains.academic.value_objects.level_code import LevelCode


class PlacementPolicy(ABC):
    @abstractmethod
    def determine_placement(
        self, score: float, levels: list[Level]
    ) -> Level | None: ...

    @abstractmethod
    def can_skip_level(self, current: LevelCode, target: LevelCode) -> bool: ...
