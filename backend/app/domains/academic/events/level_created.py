from dataclasses import dataclass


@dataclass(frozen=True)
class LevelCreated:
    level_id: str
    program_id: str
    code: str
    sequence_number: int
