from __future__ import annotations

from dataclasses import dataclass

from app.domains.admission.exceptions import InvalidAdmissionConfigurationError
from app.domains.admission.value_objects.applicant_gender import ApplicantGender

_FIRST_NAME_MAX = 100  # production `students.first_name` VARCHAR(100)
_LAST_NAME_MAX = 100  # production `students.last_name` VARCHAR(100)
_EMAIL_MAX = 255  # production `students.email` VARCHAR(255)
_PHONE_MAX = 50  # production `students.phone` VARCHAR(50)
_NAME_AR_MAX = 100  # mirrors students.first_name_ar/last_name_ar VARCHAR(100)


@dataclass(frozen=True)
class Applicant:
    """Applicant identity captured at request time — an EMBEDDED VALUE
    OBJECT shaped to the production ``students`` columns (ADR-033 §5.2;
    R-4: the island's ``Person`` entity is rejected — no second person
    record, capture-only seed data; Student BC owns the row)."""

    first_name: str
    last_name: str
    email: str | None = None
    phone: str | None = None
    # ACT-04 (P-07): capture-only Unicode identity, never derived or
    # transliterated from the Latin names (Student BC precedent).
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    # ACT-01 (OWNER DECISION 1): the one ``students`` NOT NULL column intake
    # did not previously capture. Optional here and only here: pre-ACT-01
    # requests carry none and are not backfilled, so absence blocks Student
    # materialization instead of being resolved by a default. Never inferred
    # from a name, a title or anything else.
    gender: ApplicantGender | None = None

    def __post_init__(self) -> None:
        if not self.first_name or not self.first_name.strip():
            raise InvalidAdmissionConfigurationError(
                "first_name is required"
            )
        if len(self.first_name) > _FIRST_NAME_MAX:
            raise InvalidAdmissionConfigurationError(
                f"first_name must be at most {_FIRST_NAME_MAX} characters"
            )
        if not self.last_name or not self.last_name.strip():
            raise InvalidAdmissionConfigurationError("last_name is required")
        if len(self.last_name) > _LAST_NAME_MAX:
            raise InvalidAdmissionConfigurationError(
                f"last_name must be at most {_LAST_NAME_MAX} characters"
            )
        if self.email is not None and len(self.email) > _EMAIL_MAX:
            raise InvalidAdmissionConfigurationError(
                f"email must be at most {_EMAIL_MAX} characters"
            )
        if self.phone is not None and len(self.phone) > _PHONE_MAX:
            raise InvalidAdmissionConfigurationError(
                f"phone must be at most {_PHONE_MAX} characters"
            )
        if (
            self.first_name_ar is not None
            and len(self.first_name_ar) > _NAME_AR_MAX
        ):
            raise InvalidAdmissionConfigurationError(
                f"first_name_ar must be at most {_NAME_AR_MAX} characters"
            )
        if (
            self.last_name_ar is not None
            and len(self.last_name_ar) > _NAME_AR_MAX
        ):
            raise InvalidAdmissionConfigurationError(
                f"last_name_ar must be at most {_NAME_AR_MAX} characters"
            )