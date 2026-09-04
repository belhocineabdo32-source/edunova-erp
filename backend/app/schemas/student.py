from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# BCMP-010 Students schemas (ADR-037 §4/§5).
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client.
# * The ``version`` ConcurrencyToken is never exposed at the API boundary
#   (ADR-028 P4; attendance/admission/assessment/finance/subjects
#   precedent).
# * Ratified shapes only: no cohort, no classroom, no guardian-machinery,
#   no discipline-record (ADR-037 §11 — rejected vocabulary, zero
#   production evidence).
# * Lifecycle = the stored 4-value ``studentstatus`` enum (R-8 — the
#   member names ARE the PG labels; DTO casing is the display mapping at
#   this boundary only). The state machine is ACTIVE <-> INACTIVE ONLY
#   (ADR-037 §5 — no invented transitions; the create DTO carries no
#   ``status`` — created students land ACTIVE, legacy model default).
# * ``status`` in Update payloads is the ONLY lifecycle edge (deactivate
#   replaces delete, R-1 — guarded 409 while referenced by non-terminal
#   enrollments, admission requests or assessment roster rows, R-3).


class StudentStatus(str, Enum):
    """PG name-token verbatim (R-8 — zero translation; the stored enum
    values are the member NAMES: ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED;
    lowercase display casing is mapping at this boundary only)."""

    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    GRADUATED = "GRADUATED"
    TRANSFERRED = "TRANSFERRED"


class Gender(str, Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"


class StudentBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    # GO — EXECUTE — Arabic Name Fields (2026-08-20): independent, optional
    # Arabic identity attributes. Accepted as Unicode; never required, never
    # derived from the Latin first_name/last_name. Missing -> explicit NULL.
    first_name_ar: str | None = Field(default=None, max_length=100)
    last_name_ar: str | None = Field(default=None, max_length=100)
    gender: Gender
    birth_date: date | None = None
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=255)
    guardian_name: str | None = Field(default=None, max_length=150)
    guardian_phone: str | None = Field(default=None, max_length=30)


class StudentCreate(StudentBase):
    """Ratified create payload (ADR-037 §5 — legacy parity) + RATIFIED
    identifier system (2026-08-18): ``student_code`` is now OPTIONAL.
    The server always generates the canonical ``STU-YYYY-NNNNNN``;
    a provided ``student_code`` is treated as a historical/source-system
    identifier and preserved separately as ``legacy_source_code``
    (it can never override server generation). Created students land
    ACTIVE; ``enrollment_date`` defaults to today."""

    model_config = ConfigDict(extra="forbid")

    student_code: str | None = Field(default=None, min_length=1, max_length=30)
    enrollment_date: date | None = None


class StudentUpdate(BaseModel):
    """Ratified update payload (ADR-037 §5) — field edits + the
    ``status`` lifecycle edge (deactivate replaces delete, ADR-037 R-1;
    guarded 409 when referenced, R-3; ACTIVE <-> INACTIVE only, no
    status machine). All fields optional — a PUT carrying only the
    ``status`` edge is valid (legacy StudentUpdate parity)."""

    model_config = ConfigDict(extra="forbid")

    student_code: str | None = Field(default=None, min_length=1, max_length=30)
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    # GO — EXECUTE — Arabic Name Fields (2026-08-20): independent, optional.
    first_name_ar: str | None = Field(default=None, max_length=100)
    last_name_ar: str | None = Field(default=None, max_length=100)
    gender: Gender | None = None
    birth_date: date | None = None
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=255)
    guardian_name: str | None = Field(default=None, max_length=150)
    guardian_phone: str | None = Field(default=None, max_length=30)
    status: StudentStatus | None = None


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    student_code: str
    legacy_source_code: str | None = None
    first_name: str
    last_name: str
    # GO — EXECUTE — Arabic Name Fields (2026-08-20): optional, NULLABLE.
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    gender: Gender
    birth_date: date | None = None
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    enrollment_date: date | None = None
    status: StudentStatus
    created_at: datetime | None = None
    updated_at: datetime | None = None