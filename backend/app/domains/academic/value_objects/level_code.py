from dataclasses import dataclass


@dataclass(frozen=True)
class LevelCode:
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("Level code must not be empty")
        if len(self.value) > 10:
            raise ValueError("Level code must not exceed 10 characters")

    def __str__(self) -> str:
        return self.value
