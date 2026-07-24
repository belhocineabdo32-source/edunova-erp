from dataclasses import dataclass


@dataclass(frozen=True)
class SessionDuration:
    minutes: int

    def __post_init__(self) -> None:
        if self.minutes < 15:
            raise ValueError("Session duration must be at least 15 minutes")
        if self.minutes > 240:
            raise ValueError("Session duration must not exceed 240 minutes")

    def __str__(self) -> str:
        return f"{self.minutes} minutes"
