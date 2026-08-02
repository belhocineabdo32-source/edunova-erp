from abc import ABC, abstractmethod

from app.domains.shared.identifier import EnrollmentId


class TransferPolicy(ABC):
    @abstractmethod
    def can_transfer_group(
        self, enrollment_id: EnrollmentId, current_group_id: str, target_group_id: str
    ) -> bool: ...
