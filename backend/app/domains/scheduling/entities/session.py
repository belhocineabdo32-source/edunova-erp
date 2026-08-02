from dataclasses import dataclass, field
from datetime import date, time
from uuid import UUID

from app.domains.scheduling.events.room_replaced import RoomReplaced
from app.domains.scheduling.events.session_cancelled import SessionCancelled
from app.domains.scheduling.events.teacher_replaced import TeacherReplaced
from app.domains.scheduling.exceptions.invalid_schedule import InvalidScheduleError
from app.domains.scheduling.value_objects.session_status import SessionStatus
from app.domains.scheduling.value_objects.session_type import SessionType
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class Session(Entity[UUID]):
    schedule_id: str = ""
    group_id: str = ""
    date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    teacher_id: str = ""
    room: str = ""
    status: str = SessionStatus.SCHEDULED
    session_type: str = SessionType.REGULAR
    current_unit: int = 1
    current_lesson: int = 1
    notes: str = ""
    events: list[SessionCancelled | TeacherReplaced | RoomReplaced] = field(
        default_factory=list
    )

    def cancel(self, reason: str = "") -> None:
        if not SessionStatus.can_transition_to(self.status, SessionStatus.CANCELLED):
            raise InvalidScheduleError(f"Cannot cancel session in status {self.status}")
        self.status = SessionStatus.CANCELLED
        self.notes = reason
        self.events.append(
            SessionCancelled(
                aggregate_id=str(self.id),
                aggregate_type="Session",
                session_id=self.id,
                schedule_id=self.schedule_id,
                reason=reason,
            )
        )

    def mark_completed(self) -> None:
        if not SessionStatus.can_transition_to(self.status, SessionStatus.COMPLETED):
            raise InvalidScheduleError(
                f"Cannot complete session in status {self.status}"
            )
        self.status = SessionStatus.COMPLETED

    def replace_teacher(self, new_teacher_id: str, reason: str = "") -> None:
        old_teacher = self.teacher_id
        self.teacher_id = new_teacher_id
        self.notes = reason
        self.events.append(
            TeacherReplaced(
                aggregate_id=str(self.id),
                aggregate_type="Session",
                session_id=self.id,
                schedule_id=self.schedule_id,
                previous_teacher_id=old_teacher,
                new_teacher_id=new_teacher_id,
            )
        )

    def replace_room(self, new_room: str, reason: str = "") -> None:
        old_room = self.room
        self.room = new_room
        self.notes = reason
        self.events.append(
            RoomReplaced(
                aggregate_id=str(self.id),
                aggregate_type="Session",
                session_id=self.id,
                schedule_id=self.schedule_id,
                previous_room=old_room,
                new_room=new_room,
            )
        )
