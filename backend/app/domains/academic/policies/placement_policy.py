from abc import ABC, abstractmethod


class PlacementPolicy(ABC):
    @abstractmethod
    def determine_starting_level(self, placement_score: float) -> str: ...
