from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

# ACT-26 guardian schemas — **ADR-037 §18 (AMENDMENT A1)**.
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client; ``school_id`` mirrors it in
#   every response (§18.9).
# * The ``version`` ConcurrencyToken is **never exposed** at the API
#   boundary (§18.9; ADR-028 P4).
# * ``extra="forbid"`` on every payload -> 422 (§18.9 mechanics).
# * Ratified shapes only — §18.5's "and nothing else":
#     - **no ``email``** on the guardian (R-9 names it), and no ``address``,
#       ``national_id``, ``occupation``, ``notes``, ``status`` or
#       ``is_active``;
#     - **no ``payer_id``/``is_payer``/``payer_type``/``billing_*``/
#       ``account_*``/``balance``/``discount_*``** anywhere (§18.7 — OD-8 in
#       terms), not even nullable "for later";
#     - **no ``is_primary``/``is_emergency_contact``/``can_pick_up``/
#       ``custody_status``** on the link (§18.10 item 4);
#     - **no ``family_id``/``household``**, and no sibling count or family
#       grouping (§18.6 — siblings are derived, never stored).
# * Widths mirror §18.5 exactly: ``full_name`` 150 (the width of
#   ``students.guardian_name``), ``full_name_ar`` 150, ``phone`` 30.
# * ``full_name_ar`` is independent — accepted as Unicode, never derived from
#   or auto-filled out of ``full_name`` (P-07).


class GuardianRelationship(str, Enum):
    """PG name-token verbatim (R-8) — the ``guardianrelationship`` labels of
    §18.5, Product Truth §4 verbatim. **Three labels; nothing else may be
    added to the type under this authorization.** No label is a rank: §18.10
    item 4 leaves a primary guardian undecided."""

    FATHER = "FATHER"
    MOTHER = "MOTHER"
    OTHER = "OTHER"


class GuardianCreate(BaseModel):
    """``RegisterGuardian`` payload (§18.8) — ``students.create`` (§18.9).

    A name is required; the Arabic name and the phone are not. **No
    duplicate check happens server-side** — §18.5 authorizes no unique
    constraint and §18.10 item 1 withholds every matching rule, so two
    guardians may share a name and a phone."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=1, max_length=150)
    full_name_ar: str | None = Field(default=None, max_length=150)
    phone: str | None = Field(default=None, max_length=30)


class GuardianUpdate(BaseModel):
    """``UpdateGuardian`` payload (§18.8) — ``students.update`` (§18.9).

    All three editable columns optional; omitted means unchanged. There is
    no ``status`` edge — a guardian has no lifecycle (§18.5) — and no delete
    edge (§18.10 item 2)."""

    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    full_name_ar: str | None = Field(default=None, max_length=150)
    phone: str | None = Field(default=None, max_length=30)


class GuardianResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    full_name: str
    full_name_ar: str | None = None
    phone: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class StudentGuardianLinkCreate(BaseModel):
    """``LinkGuardianToStudent`` payload (§18.8) — ``students.update``
    (§18.9: link and unlink are an update to the student's guardian set).

    The student comes from the path. Linking a pair that already exists with
    a different ``relationship`` is the in-place correction §18.5
    authorizes; with the same one it is a 409."""

    model_config = ConfigDict(extra="forbid")

    guardian_id: str = Field(min_length=1, max_length=36)
    relationship: GuardianRelationship


class StudentGuardianResponse(BaseModel):
    """One link, with its guardian composed in at read time — a read
    composition, never a stored snapshot (ADR-033 R-4 discipline)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id (ADR-027)
    student_id: str
    guardian_id: str
    relationship: GuardianRelationship
    guardian: GuardianResponse | None = None
    created_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
