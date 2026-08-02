from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AdmissionRequestDTO:
    id: str
    person_first_name: str
    person_last_name: str
    person_email: str
    person_phone: str
    desired_program_code: str
    desired_program_name: str
    status: str
    source: str
    version: int
    guardian_full_name: str | None = None
    guardian_relationship: str | None = None
    guardian_phone: str | None = None
    guardian_email: str | None = None
    desired_level_code: str | None = None
    desired_level_name: str | None = None
    preferred_schedule_days: tuple[str, ...] | None = None
    preferred_schedule_time_slot: str | None = None
    contact_attempts: list[ContactAttemptDTO] = field(default_factory=list)
    notes: list[AdmissionNoteDTO] = field(default_factory=list)


@dataclass(frozen=True)
class ContactAttemptDTO:
    id: str
    attempted_at: str | None
    result: str
    notes: str


@dataclass(frozen=True)
class AdmissionNoteDTO:
    id: str
    content: str
    created_by: str | None
    created_at: str | None
