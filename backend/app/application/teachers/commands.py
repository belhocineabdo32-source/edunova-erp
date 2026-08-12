from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.application.command import Command


@dataclass(frozen=True)
class CreateTeacherCommand(Command):
    """Ratified command (ADR-041 §11) — POST /teachers/.

    Tenant comes from the ambient ICurrentUser (ADR-027 — NEVER
    client-supplied). ``user_id`` is the legacy ``users`` anchor FK
    created by the provisioning flow (exactly ONE Identity principal +
    ONE anchor + ONE Teacher row — ADR-041 §7; the anchor row is
    created at the API boundary by the legacy adapter, then this
    command persists the Teacher row in the same transaction).
    Duplicate ``employee_code`` within the tenant -> CONFLICT 409
    (dual-enforced by the pre-existing live PG unique
    ``ix_teachers_employee_code``). Duplicate ``email`` is the Identity
    gate's authority (409 before any provisioning — identity-first,
    unchanged). Created teachers land ``is_active=true`` (legacy schema
    default — the DTO carries no ``is_active`` field)."""

    tenant_id: str
    user_id: str
    employee_code: str
    first_name: str
    last_name: str
    email: str
    phone: str | None = None
    specialization: str | None = None
    qualification: str | None = None
    hire_date: date | None = None
    salary: Decimal | None = None


@dataclass(frozen=True)
class UpdateTeacherCommand(Command):
    """Ratified command (ADR-041 §11) — PUT /teachers/{teacher_id}.

    Field edits + the ``is_active`` lifecycle edge (RT-1…RT-6 —
    deactivation replaces delete). The deactivation/reactivation
    edges COORDINATE the existing Identity machinery at the
    application layer (RT-2/RT-5 — DeactivateUserCommand /
    ReactivateUserCommand; single operation, single-writer mapping —
    RT-6):

    * ``is_active=false`` on an ACTIVE teacher -> Identity SUSPENDED
      (credentials deactivated, auth blocked) FIRST, then the
      authoritative business boolean flips (fail-closed order: a
      mid-request failure leaves the principal suspended, never the
      R-01 direction).
    * ``is_active=true`` on a SUSPENDED teacher -> the business
      boolean flips FIRST, then Identity ``User.reactivate()``
      (SUSPENDED -> ACTIVE + credentials restored, same record —
      no re-provisioning, no forced password reset).
    * ``inactive -> inactive`` edits are rejected (400 VALIDATION —
      no status machine, classes precedent ADR-039 R-07).
    * ``active -> active`` is a no-op (no 400 — classes precedent).
    * ``email`` is immutable via the API (Identity authority).
    """

    tenant_id: str
    teacher_id: str
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    specialization: str | None = None
    qualification: str | None = None
    hire_date: date | None = None
    salary: Decimal | None = None
    is_active: bool | None = None
