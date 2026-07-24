from dataclasses import dataclass


@dataclass(frozen=True)
class ProgramCreated:
    program_id: str
    code: str
    name: str
