from __future__ import annotations


class AttendanceEntryStatus:
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    EXCUSED = "EXCUSED"
    LATE = "LATE"

    @classmethod
    def valid_statuses(cls) -> set[str]:
        return {cls.PRESENT, cls.ABSENT, cls.EXCUSED, cls.LATE}
