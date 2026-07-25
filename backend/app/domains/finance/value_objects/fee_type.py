from __future__ import annotations

from enum import Enum


class FeeType(str, Enum):
    TUITION = "TUITION"
    BOOKS = "BOOKS"
    MATERIALS = "MATERIALS"
    ACTIVITIES = "ACTIVITIES"
