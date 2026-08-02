from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class Capacity(Entity[UUID]):
    max_students: int
    active_enrollment_count: int = 0

    def __post_init__(self) -> None:
        if self.max_students < 1:
            raise ValueError("Capacity must be at least 1")
        if self.active_enrollment_count < 0:
            raise ValueError("Active enrollment count must not be negative")
        if self.active_enrollment_count > self.max_students:
            raise ValueError(
                f"Active enrollment count ({self.active_enrollment_count}) "
                f"exceeds capacity ({self.max_students})"
            )

    @property
    def is_full(self) -> bool:
        return self.active_enrollment_count >= self.max_students

    @property
    def available_seats(self) -> int:
        return self.max_students - self.active_enrollment_count
