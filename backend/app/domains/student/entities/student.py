from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import Enum

from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.student.events.student_activated import StudentActivated
from app.domains.student.events.student_created import StudentCreated
from app.domains.student.events.student_deactivated import StudentDeactivated
from app.domains.student.events.student_updated import StudentUpdated
from app.domains.student.identifiers import StudentId


class StudentStatus(str, Enum):
    """Ratified student lifecycle (ADR-037 §5) — the live PG
    ``studentstatus`` enum verbatim (ADR-037 R-8: aggregate names ARE
    the PG labels — zero translation; DTO casing is display mapping at
    the schema boundary only).

    ACTIVE      — current state (created students land ACTIVE — legacy
                   model default)
    SUSPENDED   — SOFT-TERMINAL via deactivation (ADR-037 R-1 delete
                   rejected)
    GRADUATED   — SOFT-TERMINAL via deactivation
    TRANSFERRED — SOFT-TERMINAL via deactivation
    """

    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    GRADUATED = "GRADUATED"
    TRANSFERRED = "TRANSFERRED"

    @classmethod
    def inactive_states(cls) -> frozenset["StudentStatus"]:
        """The three soft-terminal (non-ACTIVE) states — the aggregate
        lifecycle is ACTIVE/INACTIVE ONLY (ADR-037 §5: no status
        machine); the enum values are stored legacy-parity data."""
        return frozenset(
            {cls.SUSPENDED, cls.GRADUATED, cls.TRANSFERRED}
        )

    @classmethod
    def from_pg(cls, value: str) -> "StudentStatus":
        """PG label -> aggregate member (name-token verbatim — the PG
        enum stores the member names; R-8 zero translation)."""
        return cls(value)


class Gender(str, Enum):
    """Ratified gender (ADR-037 §5) — the live PG ``gender`` enum
    verbatim (MALE/FEMALE, R-8)."""

    MALE = "MALE"
    FEMALE = "FEMALE"

    @classmethod
    def from_pg(cls, value: str) -> "Gender":
        return cls(value)


@dataclass(kw_only=True)
class Student(AggregateRoot[StudentId]):
    """Production-aligned Student aggregate (ADR-037 §4) — 1:1 with the
    live ``students`` table.

    Tenant-by-construction: ``tenant_id`` on every row (ADR-027).
    Lifecycle (ADR-037 §5): ACTIVE <-> INACTIVE ONLY — no status
    machine, no invented states, no delete. ``status`` carries the
    stored 4-value legacy enum (R-8): created students land ACTIVE
    (legacy model default — the create DTO carries no ``status``);
    deactivate transitions to a soft-terminal state (R-1 — delete
    REJECTED; deactivation is the replacement); reactivate returns to
    ACTIVE (unrestrained). The deactivate-guard (409 while referenced
    by any non-terminal Enrollment, any Admission request, or any
    Assessment roster row — R-3) is enforced at the
    application/repository layer (raw COUNT probe -> ConflictError).

    ``guardian_*``/``address``/``email``/``phone`` are stored
    legacy-parity attributes (R-9) — no guardian machinery, no address
    book, no invented entities.

    Reference-only anchor contract (ADR-037 §6): Enrollment (BCMP-002),
    Admission (BCMP-006) and Assessment (BCMP-007) consume
    ``students.id`` identity-only — this aggregate never navigates nor
    writes those tables (single-writer discipline).
    """

    tenant_id: str
    student_code: str
    first_name: str
    last_name: str
    # GO — EXECUTE — Student Identity & Registration Arabic Name Fields
    # (2026-08-20): independent, NULLABLE Arabic identity attributes. They
    # are NOT derived from / transliterated out of first_name/last_name and
    # are accepted as Unicode only. A missing Arabic name is an explicit
    # NULL (never auto-generated, never inferred — see act + import
    # contract). Latin first_name/last_name are unchanged.
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    gender: Gender
    # RATIFIED identifier system: historical/source-system identifier
    # preserved separately from the canonical generated STU-YYYY-NNNNNN.
    legacy_source_code: str | None = None
    birth_date: date | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    enrollment_date: date | None = None
    status: StudentStatus = StudentStatus.ACTIVE
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        student_code: str,
        first_name: str,
        last_name: str,
        first_name_ar: str | None = None,
        last_name_ar: str | None = None,
        gender: Gender,
        legacy_source_code: str | None = None,
        birth_date: date | None = None,
        email: str | None = None,
        phone: str | None = None,
        address: str | None = None,
        guardian_name: str | None = None,
        guardian_phone: str | None = None,
        enrollment_date: date | None = None,
        student_id: StudentId | None = None,
    ) -> "Student":
        """Create a student (CreateStudent) — lands ``status=ACTIVE``
        (legacy model default; the StudentCreate DTO carries no
        ``status`` field — verified live). Uniqueness of
        ``student_code`` per school is enforced at the application
        layer (409) AND by the new live PG unique constraint
        ``uq_students_school_id_student_code`` (R-2 — dual
        enforcement; today service-level only, race -> 500)."""

        final_id = student_id or StudentId(str(uuid.uuid4()))
        now = datetime.now(UTC)
        student = Student(
            id=final_id,
            tenant_id=tenant_id,
            student_code=student_code,
            legacy_source_code=legacy_source_code,
            first_name=first_name,
            last_name=last_name,
            first_name_ar=first_name_ar,
            last_name_ar=last_name_ar,
            gender=gender,
            birth_date=birth_date,
            email=email,
            phone=phone,
            address=address,
            guardian_name=guardian_name,
            guardian_phone=guardian_phone,
            enrollment_date=enrollment_date or date.today(),
            status=StudentStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        student.record_event(
            StudentCreated(
                aggregate_id=str(student.id),
                aggregate_type="Student",
                student_id=str(student.id),
                tenant_id=tenant_id,
                student_code=student_code,
                first_name=first_name,
                last_name=last_name,
                first_name_ar=first_name_ar,
                last_name_ar=last_name_ar,
                gender=gender.name,
                birth_date=birth_date,
                email=email,
                phone=phone,
                address=address,
                guardian_name=guardian_name,
                guardian_phone=guardian_phone,
                enrollment_date=student.enrollment_date,
                status=student.status.name,
            )
        )
        return student

    def update(
        self,
        *,
        student_code: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        first_name_ar: str | None = None,
        last_name_ar: str | None = None,
        gender: Gender | None = None,
        birth_date: date | None = None,
        email: str | None = None,
        phone: str | None = None,
        address: str | None = None,
        guardian_name: str | None = None,
        guardian_phone: str | None = None,
    ) -> None:
        """Field edits (UpdateStudent — ADR-037 §5). ``status`` is NOT
        an update edge — deactivate/activate have their own transitions
        (StudentDeactivated / StudentActivated)."""

        if student_code is not None:
            self.student_code = student_code
        if first_name is not None:
            self.first_name = first_name
        if last_name is not None:
            self.last_name = last_name
        if first_name_ar is not None:
            self.first_name_ar = first_name_ar
        if last_name_ar is not None:
            self.last_name_ar = last_name_ar
        if gender is not None:
            self.gender = gender
        if birth_date is not None:
            self.birth_date = birth_date
        if email is not None:
            self.email = email
        if phone is not None:
            self.phone = phone
        if address is not None:
            self.address = address
        if guardian_name is not None:
            self.guardian_name = guardian_name
        if guardian_phone is not None:
            self.guardian_phone = guardian_phone
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            StudentUpdated(
                aggregate_id=str(self.id),
                aggregate_type="Student",
                student_id=str(self.id),
                tenant_id=self.tenant_id,
                student_code=self.student_code,
                first_name=self.first_name,
                last_name=self.last_name,
                first_name_ar=self.first_name_ar,
                last_name_ar=self.last_name_ar,
                gender=self.gender.name,
                birth_date=self.birth_date,
                email=self.email,
                phone=self.phone,
                address=self.address,
                guardian_name=self.guardian_name,
                guardian_phone=self.guardian_phone,
                enrollment_date=self.enrollment_date,
                status=self.status.name,
            )
        )

    def deactivate(self, target: StudentStatus) -> None:
        """ACTIVE -> a soft-terminal state (ADR-037 R-1: delete
        rejected; guarded deactivation is the replacement — 409 while
        referenced by any non-terminal Enrollment, any Admission
        request, or any Assessment roster row; enforced at the
        application/repository layer via raw COUNT probe ->
        ConflictError). Idempotent when already inactive."""

        if self.status is not StudentStatus.ACTIVE:
            return
        if target not in StudentStatus.inactive_states():
            raise ValueError(
                "deactivate() target must be a soft-terminal state "
                f"(SUSPENDED/GRADUATED/TRANSFERRED), got {target.name}"
            )
        self.status = target
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            StudentDeactivated(
                aggregate_id=str(self.id),
                aggregate_type="Student",
                student_id=str(self.id),
                tenant_id=self.tenant_id,
                status=self.status.name,
            )
        )

    def activate(self) -> None:
        """Any soft-terminal state -> ACTIVE — restore (always
        permitted, ADR-037 §5; no guard — reactivation is
        unrestrained)."""

        if self.status is StudentStatus.ACTIVE:
            return
        self.status = StudentStatus.ACTIVE
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            StudentActivated(
                aggregate_id=str(self.id),
                aggregate_type="Student",
                student_id=str(self.id),
                tenant_id=self.tenant_id,
            )
        )

    @property
    def is_active(self) -> bool:
        """Lifecycle projection: ACTIVE <-> INACTIVE ONLY (ADR-037 §5
        — no status machine)."""
        return self.status is StudentStatus.ACTIVE
