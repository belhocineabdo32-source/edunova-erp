from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal

from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.teachers.events.teacher_created import TeacherCreated
from app.domains.teachers.events.teacher_deactivated import (
    TeacherDeactivated,
)
from app.domains.teachers.events.teacher_reactivated import (
    TeacherReactivated,
)
from app.domains.teachers.events.teacher_updated import TeacherUpdated
from app.domains.teachers.identifiers import TeacherId


@dataclass(kw_only=True)
class Teacher(AggregateRoot[TeacherId]):
    """Teacher aggregate (ADR-041 §6/§10 — Option A ratified, in-place
    modernization) — 1:1 with the live ``teachers`` catalog table (the
    9 legacy stored columns plus the additive ``tenant_id`` / ``version``
    / ``is_active`` + profile carrier columns — additive-only, ADR-028
    §12 / ADR-041 §8).

    Tenant-by-construction: ``tenant_id`` on every row (ADR-027);
    ``user_id`` is the legacy ``users`` anchor FK — the IDENTITY/LEGACY
    ANCHOR retained verbatim (ADR-041 §9/RT-4; zero retirement in this
    implementation). ``email`` is the Identity-owned business mirror —
    uniqueness stays Identity's authority (R-02 dual-unique risk
    resolved by ADR-041 RT-6: Identity is authoritative); the Teacher
    row mirrors it (NOT NULL, backfilled, immutable via the API —
    TeacherUpdate carries no email field).

    Ratified lifecycle (RT-1…RT-6): ``is_active`` boolean ONLY (no
    status machine, no enum — ADR-041 §13/RT-8). Deactivation
    (``is_active=false`` via PUT) is the SOFT-TERMINAL replacement for
    delete (RT-1 — DELETE un-routed -> 405, ``teachers.delete`` removed
    from the seed); it COORDINATES the existing Identity suspension
    machinery (DeactivateUserCommand -> SUSPENDED + credentials
    deactivated + auth blocked — RT-2) at the application layer, never
    inside this aggregate (single-writer discipline — RT-6). Reactivation
    (``is_active=true`` via PUT) is SAME-RECORD (RT-5) and coordinates
    ``User.reactivate()`` (SUSPENDED -> ACTIVE + credentials restored).
    ``inactive -> inactive`` edits are rejected (400 — classes precedent,
    ADR-039 §5 R-07; no status machine). Roles/membership are untouched
    and inert while SUSPENDED (RT-3 — Identity status gate precedes
    authorization, certified behavior).

    ``is_active`` is the AUTHORITATIVE reporting source for Teacher
    status (RT-6 — ``users.is_active`` retired from reporting).

    Unsupported vocabulary is intentionally absent (ADR-041 §14): no
    salary policy/ledger, no scheduling/workflow links, no Universal
    Person, no teaching-advisor — zero production evidence; Finance
    (ADR-040) and GroupPriceSet stay out of scope (non-goals).
    """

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
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        user_id: str,
        employee_code: str,
        first_name: str,
        last_name: str,
        email: str,
        phone: str | None = None,
        specialization: str | None = None,
        qualification: str | None = None,
        hire_date: date | None = None,
        salary: Decimal | None = None,
        teacher_id: TeacherId | None = None,
    ) -> "Teacher":
        """Create a Teacher (CreateTeacher) — lands ``is_active=true``
        (legacy schema default; the create DTO carries no ``is_active``
        field — legacy TeacherCreate parity). ``employee_code``
        uniqueness per tenant is enforced at the application layer (409)
        AND by the pre-existing live PG unique constraint
        ``ix_teachers_employee_code`` (dual enforcement, DB half
        pre-solved — ADR-041 §8 adds nothing). ``user_id`` is the legacy
        anchor FK created by the provisioning flow (exactly ONE Identity
        principal + ONE anchor + ONE Teacher row — ADR-041 §7)."""

        final_id = teacher_id or TeacherId(str(uuid.uuid4()))
        now = datetime.now(UTC)
        entity = Teacher(
            id=final_id,
            tenant_id=tenant_id,
            user_id=user_id,
            employee_code=employee_code,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            specialization=specialization,
            qualification=qualification,
            hire_date=hire_date,
            salary=salary,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        entity.record_event(
            TeacherCreated(
                aggregate_id=str(entity.id),
                aggregate_type="Teacher",
                teacher_id=str(entity.id),
                tenant_id=tenant_id,
                user_id=user_id,
                employee_code=employee_code,
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                specialization=specialization,
                qualification=qualification,
                hire_date=hire_date,
                salary=salary,
                is_active=True,
            )
        )
        return entity

    def update(
        self,
        *,
        first_name: str | None = None,
        last_name: str | None = None,
        phone: str | None = None,
        specialization: str | None = None,
        qualification: str | None = None,
        hire_date: date | None = None,
        salary: Decimal | None = None,
    ) -> None:
        """Profile/business edit (UpdateTeacher). ``email`` is immutable
        via the API (Identity authority — TeacherUpdate parity); every
        provided field is applied (``None`` fields are left untouched by
        the application layer, which only passes non-None values —
        certified classes pattern)."""

        if first_name is not None:
            self.first_name = first_name
        if last_name is not None:
            self.last_name = last_name
        if phone is not None:
            self.phone = phone
        if specialization is not None:
            self.specialization = specialization
        if qualification is not None:
            self.qualification = qualification
        if hire_date is not None:
            self.hire_date = hire_date
        if salary is not None:
            self.salary = salary
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            TeacherUpdated(
                aggregate_id=str(self.id),
                aggregate_type="Teacher",
                teacher_id=str(self.id),
                tenant_id=self.tenant_id,
                user_id=self.user_id,
                employee_code=self.employee_code,
                first_name=self.first_name,
                last_name=self.last_name,
                phone=self.phone,
                specialization=self.specialization,
                qualification=self.qualification,
                hire_date=self.hire_date,
                salary=self.salary,
                version=self.version,
            )
        )

    def deactivate(self) -> None:
        """Soft-terminal deactivation (ADR-041 RT-1) — ``is_active=true``
        -> ``false``. The Identity principal suspension is coordinated by
        the application layer (RT-2) BEFORE this aggregate mutation; this
        method only flips the authoritative reporting boolean (RT-6). The
        ``inactive -> inactive`` re-affirmation guard lives at the
        application layer (400 — classes precedent, no status machine)."""

        self.is_active = False
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            TeacherDeactivated(
                aggregate_id=str(self.id),
                aggregate_type="Teacher",
                teacher_id=str(self.id),
                tenant_id=self.tenant_id,
                user_id=self.user_id,
                employee_code=self.employee_code,
                version=self.version,
            )
        )

    def reactivate(self) -> None:
        """Same-record reactivation (ADR-041 RT-5) — ``is_active=false``
        -> ``true`` on the SAME record (no re-provisioning, no forced
        password reset). The Identity principal reactivation
        (``User.reactivate()``) is coordinated by the application layer.
        Reactivation of an already-active Teacher is a no-op decision at
        the application layer (classes precedent — no 400 for
        active -> active)."""

        self.is_active = True
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            TeacherReactivated(
                aggregate_id=str(self.id),
                aggregate_type="Teacher",
                teacher_id=str(self.id),
                tenant_id=self.tenant_id,
                user_id=self.user_id,
                employee_code=self.employee_code,
                version=self.version,
            )
        )
