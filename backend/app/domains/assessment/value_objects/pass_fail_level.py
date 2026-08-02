from __future__ import annotations

from enum import Enum


class PassFailLevel(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    NEEDS_SUPPORT = "NEEDS_SUPPORT"
    EXCELLENT = "EXCELLENT"
