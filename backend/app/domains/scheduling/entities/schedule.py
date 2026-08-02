from dataclasses import dataclass, field
from datetime import date, time
from uuid import uuid4

from app.domains.scheduling.entities.holiday import Holiday
from app.domains.scheduling.entities.room_replacement import RoomReplacement
from app.domains.scheduling.entities.session import Session
from app.domains.scheduling.entities.teacher_replacement import TeacherReplacement
from app.domains.scheduling.entities.time_slot import TimeSlot
from app.domains.scheduling.events.carry_forward_created import CarryForwardCreated
from app.domains.scheduling.events.makeup_session_created import MakeupSessionCreated
from app.domains.scheduling.events.sessions_generated import SessionsGenerated
from app.domains.scheduling.exceptions.invalid_schedule import InvalidScheduleError
from app.domains.scheduling.value_objects.session_status import SessionStatus
from app.domains.scheduling.value_objects.session_type import SessionType
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class Schedule(AggregateRoot[str]):
    group_id: str
    time_slots: list[TimeSlot] = field(default_factory=list)
    sessions: list[Session] = field(default_factory=list)
    holidays: list[Holiday] = field(default_factory=list)
    teacher_replacements: list[TeacherReplacement] = field(default_factory=list)
    room_replacements: list[RoomReplacement] = field(default_factory=list)
    is_active: bool = True

    def add_time_slot(self, slot: TimeSlot) -> None:
        self.time_slots.append(slot)

    def add_holiday(self, holiday: Holiday) -> None:
        self.holidays.append(holiday)

    def is_holiday(self, target_date: date) -> bool:
        return any(h.date == target_date for h in self.holidays)

    def generate_sessions(
        self,
        start_date: date,
        end_date: date,
        group_id: str,
        teacher_id: str,
        room: str,
        session_duration_minutes: int = 90,
    ) -> list[Session]:
        if not self.time_slots:
            raise InvalidScheduleError("Cannot generate sessions without time slots")
        if start_date >= end_date:
            raise InvalidScheduleError("Start date must be before end date")

        generated: list[Session] = []
        from datetime import timedelta

        current = start_date
        day_names = {
            0: "MONDAY",
            1: "TUESDAY",
            2: "WEDNESDAY",
            3: "THURSDAY",
            4: "FRIDAY",
            5: "SATURDAY",
            6: "SUNDAY",
        }

        while current <= end_date:
            if self.is_holiday(current):
                current += timedelta(days=1)
                continue
            day_name = day_names.get(current.weekday())
            matching_slots = [s for s in self.time_slots if s.day == day_name]
            for slot in matching_slots:
                start_time = time.fromisoformat(slot.start_time)
                end_time = time.fromisoformat(slot.end_time)
                session = Session(
                    id=uuid4(),
                    schedule_id=self.id,
                    group_id=group_id,
                    date=current,
                    start_time=start_time,
                    end_time=end_time,
                    teacher_id=teacher_id,
                    room=room,
                )
                generated.append(session)
            current += timedelta(days=1)

        self.sessions.extend(generated)
        self.record_event(
            SessionsGenerated(
                aggregate_id=self.id,
                aggregate_type="Schedule",
                schedule_id=self.id,
                group_id=group_id,
                session_count=len(generated),
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
            )
        )
        return generated

    def cancel_session(self, session_id: object, reason: str = "") -> None:
        for session in self.sessions:
            if session.id == session_id:
                session.cancel(reason)
                return
        raise InvalidScheduleError(f"Session '{session_id}' not found")

    def replace_teacher_for_session(
        self, session_id: object, new_teacher_id: str, reason: str = ""
    ) -> None:
        for session in self.sessions:
            if session.id == session_id:
                old_teacher = session.teacher_id
                session.replace_teacher(new_teacher_id, reason)
                replacement = TeacherReplacement(
                    id=str(uuid4()),
                    session_id=session.id,
                    schedule_id=self.id,
                    original_teacher_id=old_teacher,
                    replacement_teacher_id=new_teacher_id,
                    reason=reason,
                )
                self.teacher_replacements.append(replacement)
                return
        raise InvalidScheduleError(f"Session '{session_id}' not found")

    def replace_room_for_session(
        self, session_id: object, new_room: str, reason: str = ""
    ) -> None:
        for session in self.sessions:
            if session.id == session_id:
                old_room = session.room
                session.replace_room(new_room, reason)
                replacement = RoomReplacement(
                    id=str(uuid4()),
                    session_id=session.id,
                    schedule_id=self.id,
                    original_room=old_room,
                    replacement_room=new_room,
                    reason=reason,
                )
                self.room_replacements.append(replacement)
                return
        raise InvalidScheduleError(f"Session '{session_id}' not found")

    def create_makeup_session(
        self, original_session_id: object, new_date: date, reason: str = ""
    ) -> Session:
        original = self._find_session(original_session_id)
        if original is None:
            raise InvalidScheduleError(
                f"Original session '{original_session_id}' not found"
            )

        makeup = Session(
            id=uuid4(),
            schedule_id=self.id,
            group_id=original.group_id,
            date=new_date,
            start_time=original.start_time,
            end_time=original.end_time,
            teacher_id=original.teacher_id,
            room=original.room,
            status=SessionStatus.MAKEUP,
            session_type=SessionType.MAKEUP,
            current_unit=original.current_unit,
            current_lesson=original.current_lesson,
            notes=f"Makeup for session {original.id}: {reason}",
        )
        self.sessions.append(makeup)
        self.record_event(
            MakeupSessionCreated(
                aggregate_id=self.id,
                aggregate_type="Schedule",
                original_session_id=original.id,
                makeup_session_id=makeup.id,
                schedule_id=self.id,
                new_date=new_date.isoformat(),
            )
        )
        return makeup

    def create_carry_forward(
        self, original_session_id: object, reason: str = ""
    ) -> Session:
        original = self._find_session(original_session_id)
        if original is None:
            raise InvalidScheduleError(
                f"Original session '{original_session_id}' not found"
            )
        if original.status != SessionStatus.CANCELLED:
            raise InvalidScheduleError(
                "Carry forward can only be created from a cancelled session"
            )

        cf = Session(
            id=uuid4(),
            schedule_id=self.id,
            group_id=original.group_id,
            start_time=original.start_time,
            end_time=original.end_time,
            teacher_id=original.teacher_id,
            room=original.room,
            status=SessionStatus.CARRIED_FORWARD,
            session_type=SessionType.CARRIED_FORWARD,
            current_unit=original.current_unit,
            current_lesson=original.current_lesson,
            notes=f"Carry forward from session {original.id}: {reason}",
        )
        self.sessions.append(cf)
        self.record_event(
            CarryForwardCreated(
                aggregate_id=self.id,
                aggregate_type="Schedule",
                original_session_id=original.id,
                carry_forward_session_id=cf.id,
                schedule_id=self.id,
                reason=reason,
            )
        )
        return cf

    def deactivate(self) -> None:
        self.is_active = False

    def _find_session(self, session_id: object) -> Session | None:
        for s in self.sessions:
            if s.id == session_id:
                return s
        return None
