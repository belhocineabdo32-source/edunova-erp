from abc import ABC, abstractmethod


class TransferPolicy(ABC):
    @abstractmethod
    def can_transfer_group(
        self, enrollment_id: str, current_group_id: str, target_group_id: str
    ) -> bool: ...
