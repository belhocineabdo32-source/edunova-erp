from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class StudentDTO:
    """Ratified read model (ADR-037 §4 — no version exposed at the API
    boundary, ADR-028 P4; tenant_id carried on every DTO, ADR-027)."""

    id: str
    tenant_id: str
    student_code: str
    first_name: str
    last_name: str
    gender: str
    # GO — EXECUTE — Arabic Name Fields (2026-08-20): independent, NULLABLE
    # Arabic identity attributes. Not derived from first_name/last_name;
    # accepted as Unicode; never auto-generated/inferred.
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    legacy_source_code: str | None = None
    birth_date: date | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    enrollment_date: date | None = None
    status: str = "ACTIVE"
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1


@dataclass(frozen=True)
class GuardianDTO:
    """ACT-26 read model for ``guardians`` — **ADR-037 §18.5 table (1)**.

    The authorized column set and nothing more. **No ``email``** — R-9's
    "no guardian machinery (email etc.)" names it — no ``address``,
    ``national_id``, ``occupation``, ``notes``, ``status`` or
    ``is_active``, and **no payer, billing, account, balance or discount
    field** (§18.7 — OD-8 in terms; ACT-26 field 11 makes a test of that
    absence mandatory).

    ``version`` travels on the DTO as the house does it and is dropped at
    the schema boundary — never exposed at the API (§18.9; ADR-028 P4).
    """

    id: str
    tenant_id: str
    full_name: str
    full_name_ar: str | None = None
    phone: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1


@dataclass(frozen=True)
class StudentGuardianDTO:
    """ACT-26 read model for one link row — **ADR-037 §18.5 table (2)**.

    Carries the association's own fields plus the ``guardian`` it points
    at, composed at read time so a caller listing a student's guardians
    gets names without a second round trip. **A composition, not a
    snapshot**: nothing here is stored beside the link, and ADR-033 R-4's
    "snapshot prohibited" discipline is the reason the guardian is nested
    rather than flattened into copied columns.

    No ``is_primary``, no ordinal, no emergency-contact flag (§18.10 item
    4) — and position in a list of these means nothing.
    """

    id: str
    tenant_id: str
    student_id: str
    guardian_id: str
    relationship: str
    guardian: GuardianDTO | None = None
    created_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1