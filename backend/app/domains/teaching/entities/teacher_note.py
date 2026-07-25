from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class TeacherNote:
    note_id: str
    session_id: str | None
    student_id: str | None
    group_id: str
    content: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def create_session_note(
        cls, note_id: str, session_id: str, group_id: str, content: str
    ) -> TeacherNote:
        return cls(
            note_id=note_id,
            session_id=session_id,
            student_id=None,
            group_id=group_id,
            content=content,
        )

    @classmethod
    def create_student_note(
        cls,
        note_id: str,
        student_id: str,
        group_id: str,
        content: str,
        session_id: str | None = None,
    ) -> TeacherNote:
        return cls(
            note_id=note_id,
            session_id=session_id,
            student_id=student_id,
            group_id=group_id,
            content=content,
        )
