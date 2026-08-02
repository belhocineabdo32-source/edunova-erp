from app.application.command import Command
from app.domains.shared.identifier import EnrollmentId


class CreateEnrollmentCommand(Command):
    def __init__(
        self, student_id: str, group_id: str, level_code: str,
        level_name: str = "", enrollment_id: EnrollmentId | None = None,
    ) -> None:
        super().__init__()
        self.student_id = student_id
        self.group_id = group_id
        self.level_code = level_code
        self.level_name = level_name
        self.enrollment_id = enrollment_id


class ActivateEnrollmentCommand(Command):
    def __init__(self, enrollment_id: EnrollmentId) -> None:
        super().__init__()
        self.enrollment_id = enrollment_id


class PromoteEnrollmentCommand(Command):
    def __init__(
        self, enrollment_id: EnrollmentId, next_level_code: str,
        next_level_name: str = "",
    ) -> None:
        super().__init__()
        self.enrollment_id = enrollment_id
        self.next_level_code = next_level_code
        self.next_level_name = next_level_name


class TransferEnrollmentCommand(Command):
    def __init__(self, enrollment_id: EnrollmentId, new_group_id: str) -> None:
        super().__init__()
        self.enrollment_id = enrollment_id
        self.new_group_id = new_group_id


class WithdrawEnrollmentCommand(Command):
    def __init__(self, enrollment_id: EnrollmentId, reason: str = "") -> None:
        super().__init__()
        self.enrollment_id = enrollment_id
        self.reason = reason


class FailEnrollmentCommand(Command):
    def __init__(self, enrollment_id: EnrollmentId, reason: str = "") -> None:
        super().__init__()
        self.enrollment_id = enrollment_id
        self.reason = reason


class CancelEnrollmentCommand(Command):
    def __init__(self, enrollment_id: EnrollmentId, reason: str = "") -> None:
        super().__init__()
        self.enrollment_id = enrollment_id
        self.reason = reason


class CompleteEnrollmentCommand(Command):
    def __init__(self, enrollment_id: EnrollmentId) -> None:
        super().__init__()
        self.enrollment_id = enrollment_id
