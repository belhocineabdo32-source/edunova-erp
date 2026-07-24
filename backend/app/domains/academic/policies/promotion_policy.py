from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.academic.entities.level import Level


class PromotionPolicy(ABC):
    @abstractmethod
    def can_promote(self, level: Level, average_grade: float) -> bool: ...

    @abstractmethod
    def min_attendance_rate(self) -> float: ...

    @abstractmethod
    def min_passing_grade(self) -> float: ...
