from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

# BCMP-011 Academic Years schemas (ADR-038 §4/§5).
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client.
# * The ``version`` ConcurrencyToken is never exposed at the API boundary
#   (ADR-028 P4; attendance/admission/assessment/finance/subjects/students
#   precedent).
# * Ratified shapes only: no date-based auto-close engine, no pagination
#   (the legacy ``AcademicYearListResponse`` dead shape is retired —
#   ADR-038 §9), no classes/programs ownership (ADR-038 §13).
# * Lifecycle = the stored 4-value ``academicyearstatus`` enum (R-8 — the
#   member names ARE the PG labels; DTO casing is the display mapping at
#   this boundary only). The state machine is ACTIVE <-> INACTIVE ONLY
#   (ADR-038 §5 — no invented transitions; the create DTO carries no
#   ``status`` field — created years land PLANNED, or ACTIVE when created
#   as current, legacy service parity).
# * ``status`` in Update payloads is the ONLY lifecycle edge (close
#   replaces delete, R-1 — guarded 409 while any Class row references the
#   year, R-3).
# * Dual-flag single rule (R-7): ``is_current`` in create/update drives
#   the switch (⇒ ACTIVE; previous current auto-closed); clearing it does
#   NOT close the year (legacy parity).


class AcademicYearStatus(str, Enum):
    """PG name-token verbatim (R-8 — zero translation; the stored enum
    values are the member NAMES: PLANNED/ACTIVE/CLOSED/ARCHIVED;
    lowercase display casing is mapping at this boundary only)."""

    PLANNED = "PLANNED"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    ARCHIVED = "ARCHIVED"


class AcademicYearBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=50)
    start_date: date
    end_date: date


class AcademicYearCreate(AcademicYearBase):
    """Ratified create payload (ADR-038 §5) — legacy AcademicYearCreate
    parity (no status field — ACTIVE/PLANNED derived from
    ``is_current``; the current-switch demotes the previous current)."""

    model_config = ConfigDict(extra="forbid")

    is_current: bool = False


class AcademicYearUpdate(BaseModel):
    """Ratified update payload (ADR-038 §5) — field edits + the
    ``status`` lifecycle edge (close replaces delete, ADR-038 R-1;
    guarded 409 when referenced, R-3; ACTIVE <-> INACTIVE only, no
    status machine) + the ``is_current`` switch rule (R-7). All fields
    optional — a PUT carrying only the ``status`` edge is valid (legacy
    AcademicYearUpdate parity)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=50)
    start_date: date | None = None
    end_date: date | None = None
    status: AcademicYearStatus | None = None
    is_current: bool | None = None


class AcademicYearResponse(AcademicYearBase):
    """Ratified response (ADR-038 §4) — ``school_id`` mirrors
    ``tenant_id`` (ADR-027 zero translation); no version exposed
    (ADR-028 P4); status token PG-verbatim (R-8)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str
    status: AcademicYearStatus
    is_current: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None