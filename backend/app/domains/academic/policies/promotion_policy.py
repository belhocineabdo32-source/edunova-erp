from abc import ABC, abstractmethod


class PromotionPolicy(ABC):
    @abstractmethod
    def can_promote(self, current_level_code: str, next_level_code: str) -> bool: ...
