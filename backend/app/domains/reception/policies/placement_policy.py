from __future__ import annotations

from abc import ABC, abstractmethod


class PlacementPolicy(ABC):
    @abstractmethod
    def is_placement_test_required(self, program_id: str) -> bool: ...

    @abstractmethod
    def determine_group(
        self, score: float, program_id: str
    ) -> str | None: ...
