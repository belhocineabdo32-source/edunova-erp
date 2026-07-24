from dataclasses import dataclass


@dataclass(frozen=True)
class ProgramArchived:
    program_id: str
    code: str
