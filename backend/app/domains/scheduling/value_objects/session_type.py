from typing import ClassVar


class SessionType:
    REGULAR = "REGULAR"
    MAKEUP = "MAKEUP"
    CARRIED_FORWARD = "CARRIED_FORWARD"
    HOLIDAY_REPLACEMENT = "HOLIDAY_REPLACEMENT"

    _valid_types: ClassVar[set[str]] = {
        REGULAR,
        MAKEUP,
        CARRIED_FORWARD,
        HOLIDAY_REPLACEMENT,
    }

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls._valid_types
