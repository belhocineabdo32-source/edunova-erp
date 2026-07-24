from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.reception.entities.admission import Admission


class WaitingListPolicy(ABC):
    @abstractmethod
    def can_add_to_waiting_list(self, admission: Admission) -> bool: ...

    @abstractmethod
    def priority_score(self, admission: Admission) -> float: ...
