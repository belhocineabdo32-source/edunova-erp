from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# BCMP-012 Classes schemas (ADR-039 §4/§5/§9).
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client.
# * The ``version`` ConcurrencyToken is never exposed at the API boundary
#   (ADR-028 P4; attendance/admission/assessment/finance/subjects/
#   students/academic_years precedent).
# * Ratified shapes only: no room, no timetable, no shift, no level
#   anchor, no teacher-assignment, no roster (ADR-039 §13/OQ-2/3/9 —
#   rejected vocabulary, zero production evidence).
# * ``is_active`` is the ONLY lifecycle attribute (ADR-039 §5 R-07) — a
#   boolean toggle; deactivation (false) is the delete replacement
#   (R-1: physical DELETE rejected -> 405; ``classes.delete`` removed).
#   ``inactive -> inactive`` edits -> 400 (no status machine).
# * ``program_id`` / ``academic_year_id`` are identity-only anchors
#   (R-9): same-tenant existence -> 404 (R-02/R-03), re-probed on
#   update re-pointing (R-08).
# * Response body is the legacy ``ClassResponse`` shape verbatim
#   (ADR-039 §9/§12 — request/response bodies unchanged; ``school_id``
#   mirror present; no created_at/updated_at in the legacy shape — kept).


class ClassBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    capacity: int = Field(default=30, ge=1)
    display_order: int = Field(default=1, ge=1)
    is_active: bool = True


class ClassCreate(ClassBase):
    """Ratified create payload (ADR-039 §5) — legacy ClassCreate parity
    (code/name/program_id/academic_year_id required; ``is_active`` not
    accepted — created classes land active, legacy schema default;
    capacity defaults 30, display_order defaults 1 — R-04/R-05)."""

    model_config = ConfigDict(extra="forbid")

    program_id: str = Field(min_length=1, max_length=36)
    academic_year_id: str = Field(min_length=1, max_length=36)


class ClassUpdate(BaseModel):
    """Ratified update payload (ADR-039 §5) — field edits + the
    ``is_active`` lifecycle edge (deactivate replaces delete, R-1;
    structural guard — empty registry today; ``inactive -> inactive``
    400, R-07). All fields optional — a PUT carrying only the
    ``is_active`` edge is valid (legacy ClassUpdate parity)."""

    model_config = ConfigDict(extra="forbid")

    program_id: str | None = Field(default=None, min_length=1, max_length=36)
    academic_year_id: str | None = Field(
        default=None, min_length=1, max_length=36
    )
    code: str | None = Field(default=None, min_length=1, max_length=20)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    capacity: int | None = Field(default=None, ge=1)
    display_order: int | None = Field(default=None, ge=1)
    is_active: bool | None = None


class ClassResponse(ClassBase):
    """Legacy response shape verbatim (ADR-039 §9/§12 — unchanged;
    ``school_id`` mirrors ``tenant_id``, ADR-027; no version)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    program_id: str
    academic_year_id: str