from app.application.command import Command
from app.domains.shared.identifier import EnrollmentId


class CreateEnrollmentCommand(Command):
    """ADR-029 §6.3/§6.4 — group optional, ratified initial states, refs + tenant."""

    def __init__(
        self,
        student_id: str,
        subject_id: str,
        program_id: str,
        level_id: str,
        level_code: str,
        tenant_id: str,
        level_name: str = "",
        group_id: str | None = None,
        initial_status: str = "PENDING",
        enrollment_id: EnrollmentId | None = None,
    ) -> None:
        super().__init__()
        self.student_id = student_id
        self.subject_id = subject_id
        self.program_id = program_id
        self.level_id = level_id
        self.level_code = level_code
        self.level_name = level_name
        self.tenant_id = tenant_id
        self.group_id = group_id
        self.initial_status = initial_status
        self.enrollment_id = enrollment_id


class AssignGroupEnrollmentCommand(Command):
    """ADR-029 §6.2 — assign/reassign a group (status unchanged)."""

    def __init__(self, enrollment_id: EnrollmentId, group_id: str) -> None:
        super().__init__()
        self.enrollment_id = enrollment_id
        self.group_id = group_id


class ActivateEnrollmentCommand(Command):
    def __init__(self, enrollment_id: EnrollmentId) -> None:
        super().__init__()
        self.enrollment_id = enrollment_id


class PauseEnrollmentCommand(Command):
    """ADR-029 §6.2 — ACTIVE -> PAUSED."""

    def __init__(self, enrollment_id: EnrollmentId) -> None:
        super().__init__()
        self.enrollment_id = enrollment_id


class ResumeEnrollmentCommand(Command):
    """ADR-029 §6.2 — PAUSED -> ACTIVE."""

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
    """Terminal transfer (ADR-029 §6.2 re-reservation)."""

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
