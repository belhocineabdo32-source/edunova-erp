from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class DayOfWeek(ValueObject):
    value: str
    _valid_days: tuple[str, ...] = (
        "MONDAY",
        "TUESDAY",
        "WEDNESDAY",
        "THURSDAY",
        "FRIDAY",
        "SATURDAY",
        "SUNDAY",
    )

    def __post_init__(self) -> None:
        if self.value not in self._valid_days:
            raise ValueError(
                f"Invalid day '{self.value}'. Must be one of {self._valid_days}"
            )

    def __str__(self) -> str:
        return self.value
