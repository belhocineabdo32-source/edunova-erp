from __future__ import annotations

from enum import Enum


class AttendanceStatus(str, Enum):
    """Production attendance status — PG enum ``attendancestatus`` name-tokens
    (ADR-032 §4.2; BCMP-005 Discovery §2.1): PRESENT/LATE/ABSENT/EXCUSED.

    Single-value record semantics only — there is NO attendance lifecycle
    (ADR-032 §5): no states, no transitions, no correction/lock concepts.
    Values are the PG name-tokens verbatim (zero translation); the only
    value-level mapping is enum-name ↔ API-serialization at the schema
    boundary (ADR-032 §10 — legacy ``app/schemas/attendance.py`` preserved
    verbatim).
    """

    PRESENT = "PRESENT"
    LATE = "LATE"
    ABSENT = "ABSENT"
    EXCUSED = "EXCUSED"
