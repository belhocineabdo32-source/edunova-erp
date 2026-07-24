from dataclasses import dataclass


@dataclass(frozen=True)
class SessionsPerWeek:
    count: int

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("Sessions per week must be at least 1")
        if self.count > 7:
            raise ValueError("Sessions per week must not exceed 7")
