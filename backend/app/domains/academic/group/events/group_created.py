from dataclasses import dataclass


@dataclass(frozen=True)
class GroupCreated:
    group_id: str
    program_id: str
    level_id: str
    name: str
