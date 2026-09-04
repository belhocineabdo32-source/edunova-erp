"""ACT-16 §2/§6 — the authorized destination, proven before any write.

The seed writes to exactly one tenant: the dedicated EduNova DEMO tenant.
``resolve_demo_tenant`` is the only way the rest of the package learns a
tenant id, and it refuses to return one unless the ``schools`` row it found
is provably that tenant.

**Why a code lookup alone is not enough.** ``§2``: "Never write to an
arbitrary tenant merely because a School row exists." A code is a single
mutable column; a row that carries the demo code but a production name is
not the demo tenant. So the proof is the full identity that
``scripts/create_school.py`` writes — code AND name AND email — plus the
requirement that exactly one row carries the code. Any mismatch, any
absence and any ambiguity STOPS the seed with nothing written.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from app.domains.shared.current_user import SystemIdentity
from app.domains.shared.result import Result
from app.models.school import School

# The dedicated demo tenant's identity, verbatim from
# ``scripts/create_school.py`` — the row that script creates is the ONLY
# authorized destination (§2).
DEMO_SCHOOL_CODE = "EDU001"
DEMO_SCHOOL_NAME = "EduNova Demo School"
DEMO_SCHOOL_EMAIL = "admin@edunova.com"


class DemoTenantNotProven(RuntimeError):
    """The target could not be proven to be the dedicated demo tenant.

    Raised instead of returning a tenant id, so a caller cannot proceed
    with an unproven destination: there is no "best effort" tenant here.
    """


def resolve_demo_tenant(session: Session) -> str:
    """Return the demo tenant id, or raise ``DemoTenantNotProven``.

    Reads only. Never creates the school: provisioning a tenant is not
    demo-data seeding, and a seed that could create its own destination
    could create one anywhere.
    """
    rows = session.query(School).filter(School.code == DEMO_SCHOOL_CODE).all()
    if not rows:
        raise DemoTenantNotProven(
            f"No school with code {DEMO_SCHOOL_CODE!r} exists — run "
            "scripts/create_school.py first. Refusing to seed: the demo "
            "tenant could not be proven (ACT-16 §2)."
        )
    if len(rows) > 1:
        raise DemoTenantNotProven(
            f"{len(rows)} schools carry code {DEMO_SCHOOL_CODE!r} — the demo "
            "tenant is ambiguous. Refusing to seed (ACT-16 §2)."
        )
    school = rows[0]
    mismatches = [
        f"{field}: expected {expected!r}, found {actual!r}"
        for field, expected, actual in (
            ("name", DEMO_SCHOOL_NAME, school.name),
            ("email", DEMO_SCHOOL_EMAIL, school.email),
        )
        if expected != actual
    ]
    if mismatches:
        raise DemoTenantNotProven(
            f"The school with code {DEMO_SCHOOL_CODE!r} does not match the "
            "dedicated demo tenant's identity (" + "; ".join(mismatches) + "). "
            "Refusing to seed: no production tenant may be touched "
            "(ACT-16 §2)."
        )
    return str(school.id)


DEMO_ADMIN_EMAIL = "admin@edunova.com"


def resolve_demo_actor(session: Session) -> str | None:
    """The demo admin's identity-user id, for the ``*_by`` audit columns.

    Every ``*_by`` column the certified handlers write is a nullable
    ``String(100)`` capture — no FK, no lookup — and each command documents
    it as empty-safe. Attributing the seeded operator acts to the demo
    tenant's own admin principal (``scripts/create_admin.py``) is what makes
    the audit surfaces legible in the demo instead of a column of NULLs.

    Read-only, and it never provisions the admin: if the principal is absent
    the seed proceeds unattributed rather than inventing an identity.
    """
    from app.domains.identity.value_objects.email import Email
    from app.infrastructure.persistence.identity.user_repository import (
        SqlAlchemyUserRepository,
    )

    user = SqlAlchemyUserRepository(session).get_by_email(
        Email(value=DEMO_ADMIN_EMAIL)
    )
    return str(user.id) if user is not None else None


@dataclass(frozen=True)
class DemoContext:
    """Everything a seed step needs, and nothing that lets it pick a tenant.

    ``tenant_id`` is always the value ``resolve_demo_tenant`` proved.
    ``actor_id`` is what lands in the certified handlers' ``*_by`` audit
    columns; ``actor`` is the ambient ``ICurrentUser`` for the few
    collaborators that want one — ``SystemIdentity``, because the seed is
    the system rather than a live session.
    """

    session: Session
    tenant_id: str
    actor_id: str | None = None
    actor: SystemIdentity = field(default_factory=SystemIdentity)


class SeedFailure(RuntimeError):
    """A certified handler refused a seed command.

    The seed never works around a refusal: a refused command means the
    scenario asked for something the shipped rules do not allow, which is
    the seed's bug, not the domain's.
    """


def run(handler: Any, command: Any, what: str) -> Any:
    """Invoke a certified handler and unwrap its ``Result``.

    Every write in this package goes through here, so "the seed used the
    certified handler" is checkable by grep rather than by reading.
    """
    result: Result = handler.handle(command)
    if result.is_failure:
        raise SeedFailure(f"{what} failed: {result.error_or_none()}")
    return result.unwrap()


def code_of(row: Any, attr: str = "code") -> str:
    """The plain-string code of a row whose code may be a value object."""
    value = getattr(row, attr)
    return getattr(value, "value", value) if not isinstance(value, str) else value
