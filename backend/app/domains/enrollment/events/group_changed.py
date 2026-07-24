from dataclasses import dataclass


@dataclass(frozen=True)
class GroupChanged:
    enrollment_id: str
    previous_group_id: str
    new_group_id: str
