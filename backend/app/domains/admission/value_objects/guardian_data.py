from __future__ import annotations

from dataclasses import dataclass

from app.domains.admission.exceptions import InvalidAdmissionConfigurationError

_NAME_MAX = 150  # production `students.guardian_name` VARCHAR(150)
_PHONE_MAX = 50  # production `students.guardian_phone` VARCHAR(50)


@dataclass(frozen=True)
class GuardianData:
    """Guardian seed data — an EMBEDDED VALUE OBJECT shaped to the
    production ``students.guardian_name`` / ``students.guardian_phone``
    columns (ADR-033 §5.2; R-4: the island's ``Guardian`` entity is
    rejected — Student BC owns guardian fields; capture-only seed data)."""

    guardian_name: str | None = None
    guardian_phone: str | None = None

    def __post_init__(self) -> None:
        if self.guardian_name is not None and len(self.guardian_name) > _NAME_MAX:
            raise InvalidAdmissionConfigurationError(
                f"guardian_name must be at most {_NAME_MAX} characters"
            )
        if self.guardian_phone is not None and len(self.guardian_phone) > _PHONE_MAX:
            raise InvalidAdmissionConfigurationError(
                f"guardian_phone must be at most {_PHONE_MAX} characters"
            )