from __future__ import annotations

from abc import ABC
from typing import Generic, TypeVar

from app.domains.shared.guard import Guard

T = TypeVar("T")


class Identifier(ABC, Generic[T]):
    def __init__(self, value: T) -> None:
        self._value = value

    @property
    def value(self) -> T:
        return self._value

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, type(self)):
            return NotImplemented
        return self._value == other._value

    def __hash__(self) -> int:
        return hash((type(self), self._value))

    def __str__(self) -> str:
        return str(self._value)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._value!r})"


class PersonId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "PersonId")
        super().__init__(value)


class UserId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "UserId")
        super().__init__(value)


class RoleId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "RoleId")
        super().__init__(value)


class PermissionId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "PermissionId")
        super().__init__(value)


class ProgramId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "ProgramId")
        super().__init__(value)


class AdmissionRequestId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AdmissionRequestId")
        super().__init__(value)


class EnrollmentId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "EnrollmentId")
        super().__init__(value)


class GroupId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "GroupId")
        super().__init__(value)


class AssessmentId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AssessmentId")
        super().__init__(value)


class LessonId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "LessonId")
        super().__init__(value)


class AttendanceId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AttendanceId")
        super().__init__(value)


class BillingAccountId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "BillingAccountId")
        super().__init__(value)


class CashSessionId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "CashSessionId")
        super().__init__(value)


class PaymentRequestId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "PaymentRequestId")
        super().__init__(value)


class ScheduleId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "ScheduleId")
        super().__init__(value)


class WorkflowDefinitionId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "WorkflowDefinitionId")
        super().__init__(value)


class WorkflowExecutionId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "WorkflowExecutionId")
        super().__init__(value)
