from __future__ import annotations

from abc import ABC, abstractmethod


class GroupPriceGateway(ABC):
    @abstractmethod
    def get_tuition_price(self, student_id: str) -> float | None: ...

    @abstractmethod
    def get_book_prices(self, student_id: str) -> dict[str, float]: ...


class EnrollmentGateway(ABC):
    @abstractmethod
    def validate_enrollment(self, enrollment_id: str) -> bool: ...

    @abstractmethod
    def get_student_id(self, enrollment_id: str) -> str | None: ...
