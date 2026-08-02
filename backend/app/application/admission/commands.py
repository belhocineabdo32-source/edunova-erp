from __future__ import annotations

from datetime import datetime

from app.application.command import Command


class CreateAdmissionRequestCommand(Command):
    def __init__(
        self,
        person_first_name: str,
        person_last_name: str,
        person_email: str,
        person_phone: str,
        desired_program_code: str,
        desired_program_name: str,
        guardian_full_name: str | None = None,
        guardian_relationship: str | None = None,
        guardian_phone: str | None = None,
        guardian_email: str | None = None,
        desired_level_code: str | None = None,
        desired_level_name: str | None = None,
        preferred_schedule_days: tuple[str, ...] | None = None,
        preferred_schedule_time_slot: str | None = None,
        source: str = "",
        request_id: str | None = None,
    ) -> None:
        super().__init__()
        self.person_first_name = person_first_name
        self.person_last_name = person_last_name
        self.person_email = person_email
        self.person_phone = person_phone
        self.desired_program_code = desired_program_code
        self.desired_program_name = desired_program_name
        self.guardian_full_name = guardian_full_name
        self.guardian_relationship = guardian_relationship
        self.guardian_phone = guardian_phone
        self.guardian_email = guardian_email
        self.desired_level_code = desired_level_code
        self.desired_level_name = desired_level_name
        self.preferred_schedule_days = preferred_schedule_days
        self.preferred_schedule_time_slot = preferred_schedule_time_slot
        self.source = source
        self.request_id = request_id


class QueueAdmissionRequestCommand(Command):
    def __init__(self, request_id: str) -> None:
        super().__init__()
        self.request_id = request_id


class ScheduleContactCommand(Command):
    def __init__(self, request_id: str, scheduled_at: datetime, scheduled_by: str) -> None:
        super().__init__()
        self.request_id = request_id
        self.scheduled_at = scheduled_at
        self.scheduled_by = scheduled_by


class RecordContactCommand(Command):
    def __init__(self, request_id: str, result: str, contacted_by: str) -> None:
        super().__init__()
        self.request_id = request_id
        self.result = result
        self.contacted_by = contacted_by


class ConfirmRegistrationCommand(Command):
    def __init__(self, request_id: str, confirmed_by: str) -> None:
        super().__init__()
        self.request_id = request_id
        self.confirmed_by = confirmed_by


class DeferRegistrationCommand(Command):
    def __init__(self, request_id: str, reason: str, defer_until: datetime | None = None) -> None:
        super().__init__()
        self.request_id = request_id
        self.reason = reason
        self.defer_until = defer_until


class DeclineRegistrationCommand(Command):
    def __init__(self, request_id: str, reason: str) -> None:
        super().__init__()
        self.request_id = request_id
        self.reason = reason


class CancelAdmissionRequestCommand(Command):
    def __init__(self, request_id: str, reason: str) -> None:
        super().__init__()
        self.request_id = request_id
        self.reason = reason


class RequeueAdmissionRequestCommand(Command):
    def __init__(self, request_id: str) -> None:
        super().__init__()
        self.request_id = request_id


class RescheduleContactCommand(Command):
    def __init__(self, request_id: str) -> None:
        super().__init__()
        self.request_id = request_id


class RequestEnrollmentCommand(Command):
    def __init__(self, request_id: str, enrolled_by: str, target_date: datetime | None = None) -> None:
        super().__init__()
        self.request_id = request_id
        self.enrolled_by = enrolled_by
        self.target_date = target_date


class AddAdmissionNoteCommand(Command):
    def __init__(self, request_id: str, content: str, created_by: str) -> None:
        super().__init__()
        self.request_id = request_id
        self.content = content
        self.created_by = created_by
