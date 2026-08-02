from __future__ import annotations

import re
from dataclasses import dataclass

from app.domains.shared.guard import Guard
from app.domains.shared.value_object import ValueObject

_SEGMENT_PATTERN = re.compile(r"^[a-z0-9_]+$")


@dataclass(frozen=True, kw_only=True)
class PermissionCode(ValueObject):
    value: str

    def __post_init__(self) -> None:
        Guard.against_empty(self.value, "PermissionCode")
        segments = self.value.split(".")
        if len(segments) < 2:
            raise ValueError(
                f"PermissionCode must be '<module>.<action>[.<resource>][.<scope>]': {self.value!r}"
            )
        for segment in segments:
            if not _SEGMENT_PATTERN.match(segment):
                raise ValueError(f"PermissionCode segment {segment!r} is invalid")

    @property
    def module(self) -> str:
        return self.value.split(".", 1)[0]

    @property
    def action(self) -> str:
        return self.value.split(".", 1)[1]

    def __str__(self) -> str:
        return self.value
