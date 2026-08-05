from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# BCMP-009 Subjects schemas (ADR-036 §4/§5).
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client.
# * The ``version`` ConcurrencyToken is never exposed at the API boundary
#   (ADR-028 P4; attendance/admission/assessment/finance precedent).
# * Ratified shapes only: no course, no curriculum, no subject-category,
#   no discipline, no module, no subject-type (ADR-036 §11 — rejected
#   vocabulary, zero production evidence).
# * ``is_active`` is the ONLY lifecycle attribute (ADR-036 §5) — a
#   boolean toggle; deactivation (false) is the delete replacement.


class SubjectCreate(BaseModel):
    """Ratified create payload (ADR-036 §5) — legacy SubjectCreate
    parity (code/name required; display_order defaults to 1; created
    subjects land is_active=true)."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    display_order: int = Field(default=1, ge=0, le=9999)
    color: str | None = Field(default=None, max_length=20)
    icon: str | None = Field(default=None, max_length=100)


class SubjectUpdate(BaseModel):
    """Ratified update payload (ADR-036 §5) — field edits + the
    ``is_active`` lifecycle edge (deactivate replaces delete, ADR-036
    R-1; guarded 409 when referenced by live enrollments/groups)."""

    model_config = ConfigDict(extra="forbid")

    code: str | None = Field(default=None, min_length=1, max_length=20)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    display_order: int | None = Field(default=None, ge=0, le=9999)
    color: str | None = Field(default=None, max_length=20)
    icon: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    code: str
    name: str
    description: str | None = None
    display_order: int
    color: str | None = None
    icon: str | None = None
    is_active: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None