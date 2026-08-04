from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# BCMP-006 Admission schemas (ADR-033 §5.2/§5.3).
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client.
# * The ``version`` ConcurrencyToken is never exposed at the API boundary
#   (ADR-028 P4; attendance precedent).
# * Field shapes mirror the production ``students`` columns (applicant seed
#   parity — ADR-033 §5.2) and the ratified ``admission_notes.content``
#   bound (<= 2000).


class AdmissionRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    program_id: str
    level_id: str
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    guardian_name: str | None = Field(default=None, max_length=150)
    guardian_phone: str | None = Field(default=None, max_length=50)
    student_id: str | None = None


class AdmissionRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    first_name: str
    last_name: str
    program_id: str
    level_id: str
    status: str
    email: str | None = None
    phone: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    student_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class EnrollmentConfirmationCreate(BaseModel):
    """ADR-033 §8 intake — the enrollment row is created through the
    Enrollment BC's OWN surface; this body only references the confirmed
    row (``enrollment_id``) and optionally the produced ``student_id``
    (empty-safe — the enrollment row's student is the source of truth)."""

    model_config = ConfigDict(extra="forbid")

    enrollment_id: str
    student_id: str | None = None


class AdmissionNoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=2000)


class AdmissionNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    admission_request_id: str
    content: str
    created_by: str | None = None
    created_at: datetime | None = None