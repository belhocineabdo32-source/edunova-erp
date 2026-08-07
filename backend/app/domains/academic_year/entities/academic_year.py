from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import Enum

from app.domains.academic_year.events.academic_year_closed import (
    AcademicYearClosed,
)
from app.domains.academic_year.events.academic_year_created import (
    AcademicYearCreated,
)
from app.domains.academic_year.events.academic_year_reactivated import (
    AcademicYearReactivated,
)
from app.domains.academic_year.events.academic_year_updated import (
    AcademicYearUpdated,
)
from app.domains.academic_year.identifiers import AcademicYearId
from app.domains.shared.aggregate_root import AggregateRoot


class AcademicYearStatus(str, Enum):
    """Ratified academic-year lifecycle (ADR-038 §5) — the live PG
    ``academicyearstatus`` enum verbatim (ADR-038 R-8: aggregate names
    ARE the PG labels — zero translation; DTO casing is display mapping
    at the schema boundary only).

    PLANNED  — pre-active (default for newly created non-current years)
    ACTIVE   — the current operating year
    CLOSED   — SOFT-TERMINAL via deactivation (ADR-038 R-1 delete
               rejected); the previous current year lands here when the
               current year switches (ADR-038 R-7 single rule)
    ARCHIVED — SOFT-TERMINAL via deactivation
    """

    PLANNED = "PLANNED"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    ARCHIVED = "ARCHIVED"

    @classmethod
    def inactive_states(cls) -> frozenset["AcademicYearStatus"]:
        """The soft-terminal (non-ACTIVE) states — the aggregate
        lifecycle is ACTIVE/INACTIVE ONLY (ADR-038 R-7: no status
        machine); the enum values are stored legacy-parity data."""
        return frozenset({cls.CLOSED, cls.ARCHIVED})

    @classmethod
    def from_pg(cls, value: str) -> "AcademicYearStatus":
        """PG label -> aggregate member (name-token verbatim — the PG
        enum stores the member names; R-8 zero translation)."""
        return cls(value)


@dataclass(kw_only=True)
class AcademicYear(AggregateRoot[AcademicYearId]):
    """Production-aligned AcademicYear aggregate (ADR-038 §4) — 1:1 with
    the live ``academic_years`` table (9 ratified columns + additive
    ``tenant_id``/``version``).

    Tenant-by-construction: ``tenant_id`` on every row (ADR-027).
    Lifecycle (ADR-038 §5): ACTIVE <-> INACTIVE ONLY — no status
    machine, no invented states, no delete. ``status`` carries the
    stored 4-value legacy enum (R-8): created years land PLANNED, or
    ACTIVE when created as current (legacy service parity); deactivate
    transitions to a soft-terminal state CLOSED/ARCHIVED (R-1 — delete
    REJECTED); reactivate returns to ACTIVE (unrestrained).

    Dual-flag single rule (ADR-038 R-7): the legacy ``status`` +
    ``is_current`` columns are BOTH stored legacy-parity; the one
    governing rule is ``is_current=True => status ACTIVE``, and
    switching the current year auto-closes the previous current
    (``is_current=False``, ``status=CLOSED``) inside the same
    transaction (handled at the application layer — the demoted year is
    a separate aggregate; legacy service parity, no invented date-based
    auto-close engine — recorded v1.1 non-goal).

    The deactivate-guard (409 while any tenant-scoped Class row
    references the year — ADR-038 R-3) is enforced at the
    application/repository layer (raw COUNT probe -> ConflictError) for
    the explicit PUT status deactivation path. The switch-induced
    auto-close of the previous current year is the ratified single rule
    (ADR-038 R-7) and is NOT separately guarded (legacy parity —
    schools switch years while the previous year's classes remain as
    records; Classes is a legacy, uncertified BC, ADR-038 §13).

    Reference-only anchor contract (ADR-038 §6): the certified
    Enrollment BC (BCMP-002) consumes ``academic_year_id`` identity-only
    (no model import, no FK — Discovery E-7); Classes (legacy, ranked
    last in ADR-028 §1) keeps the frozen legacy ``AcademicYearRepository``
    reader (R-4) — this aggregate never navigates nor writes those
    tables (single-writer discipline).
    """

    tenant_id: str
    name: str
    start_date: date
    end_date: date
    status: AcademicYearStatus = AcademicYearStatus.PLANNED
    is_current: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        name: str,
        start_date: date,
        end_date: date,
        is_current: bool = False,
        academic_year_id: AcademicYearId | None = None,
    ) -> "AcademicYear":
        """Create an academic year (CreateAcademicYear — ADR-038 §5).
        Lands ``status=ACTIVE`` when ``is_current=True`` else PLANNED
        (legacy service parity — the create DTO carries no ``status``
        field; the ACTIVE/PLANNED choice is derived from ``is_current``).
        Name uniqueness (per school) is enforced at the application
        layer (409) AND by the live PG unique
        ``uq_school_academic_year (school_id, name)`` (ADR-038 R-2 —
        dual enforcement; the DB unique pre-exists)."""

        final_id = academic_year_id or AcademicYearId(str(uuid.uuid4()))
        now = datetime.now(UTC)
        status = (
            AcademicYearStatus.ACTIVE
            if is_current
            else AcademicYearStatus.PLANNED
        )
        year = AcademicYear(
            id=final_id,
            tenant_id=tenant_id,
            name=name,
            start_date=start_date,
            end_date=end_date,
            status=status,
            is_current=is_current,
            created_at=now,
            updated_at=now,
        )
        year.record_event(
            AcademicYearCreated(
                aggregate_id=str(year.id),
                aggregate_type="AcademicYear",
                academic_year_id=str(year.id),
                tenant_id=tenant_id,
                name=name,
                start_date=start_date,
                end_date=end_date,
                status=status.name,
                is_current=is_current,
            )
        )
        return year

    def update(
        self,
        *,
        name: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> None:
        """Field edits (UpdateAcademicYear — ADR-038 §5). ``status`` is
        NOT an update edge — close/reactivate have their own transitions
        (AcademicYearClosed / AcademicYearReactivated); ``is_current``
        is driven by the ratified switch rule at the application layer
        (``mark_current`` below + sibling demotion)."""

        if name is not None:
            self.name = name
        if start_date is not None:
            self.start_date = start_date
        if end_date is not None:
            self.end_date = end_date
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            AcademicYearUpdated(
                aggregate_id=str(self.id),
                aggregate_type="AcademicYear",
                academic_year_id=str(self.id),
                tenant_id=self.tenant_id,
                name=self.name,
                start_date=self.start_date,
                end_date=self.end_date,
                status=self.status.name,
                is_current=self.is_current,
            )
        )

    def close(self, target: AcademicYearStatus) -> None:
        """ACTIVE -> a soft-terminal state (ADR-038 R-1: delete rejected;
        guarded deactivation is the replacement — 409 while any
        tenant-scoped Class row references the year; enforced at the
        application/repository layer via raw COUNT probe ->
        ConflictError, explicit PUT status path only). Idempotent when
        already inactive."""

        if self.status is not AcademicYearStatus.ACTIVE:
            return
        if target not in AcademicYearStatus.inactive_states():
            raise ValueError(
                "close() target must be a soft-terminal state "
                f"(CLOSED/ARCHIVED), got {target.name}"
            )
        self.status = target
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            AcademicYearClosed(
                aggregate_id=str(self.id),
                aggregate_type="AcademicYear",
                academic_year_id=str(self.id),
                tenant_id=self.tenant_id,
                status=self.status.name,
            )
        )

    def reactivate(self) -> None:
        """Any soft-terminal state -> ACTIVE — restore (always
        permitted, ADR-038 §5; no guard — reactivation is
        unrestrained)."""

        if self.status is AcademicYearStatus.ACTIVE:
            return
        self.status = AcademicYearStatus.ACTIVE
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            AcademicYearReactivated(
                aggregate_id=str(self.id),
                aggregate_type="AcademicYear",
                academic_year_id=str(self.id),
                tenant_id=self.tenant_id,
            )
        )

    def set_current(self) -> None:
        """Directional toggle of the current-year switch on the TARGET
        year (ADR-038 R-7 single rule): ``is_current=True => status
        ACTIVE``. The previous current year is demoted (CLOSED,
        ``is_current=False``) by the application layer on the sibling
        aggregate inside the same transaction (legacy auto-close rule
        ratified). Idempotent when already current+ACTIVE."""

        if self.is_current and self.status is AcademicYearStatus.ACTIVE:
            return
        self.is_current = True
        if self.status is not AcademicYearStatus.ACTIVE:
            self.reactivate()
        else:
            self.updated_at = datetime.now(UTC)
            self._increment_version()
            self.record_event(
                AcademicYearUpdated(
                    aggregate_id=str(self.id),
                    aggregate_type="AcademicYear",
                    academic_year_id=str(self.id),
                    tenant_id=self.tenant_id,
                    name=self.name,
                    start_date=self.start_date,
                    end_date=self.end_date,
                    status=self.status.name,
                    is_current=self.is_current,
                )
            )

    def demote_from_current(self) -> None:
        """Sibling side of the switch rule (ADR-038 R-7): the PREVIOUS
        current year is auto-closed (``is_current=False``,
        ``status=CLOSED``) inside the same transaction as the switch —
        legacy service parity, ratified as the single rule (no separate
        guard, ADR-038 R-7; no date-based engine — v1.1 non-goal)."""

        self.is_current = False
        if self.status is AcademicYearStatus.ACTIVE:
            self.close(AcademicYearStatus.CLOSED)
        else:
            self.updated_at = datetime.now(UTC)
            self._increment_version()
            self.record_event(
                AcademicYearUpdated(
                    aggregate_id=str(self.id),
                    aggregate_type="AcademicYear",
                    academic_year_id=str(self.id),
                    tenant_id=self.tenant_id,
                    name=self.name,
                    start_date=self.start_date,
                    end_date=self.end_date,
                    status=self.status.name,
                    is_current=self.is_current,
                )
            )

    def clear_current(self) -> None:
        """Explicit un-set of the current flag (PUT ``is_current=False``
        — legacy service parity: the legacy update merely cleared the
        flag; the status is untouched). No auto-close — the close only
        happens through the explicit status edge (guarded) or the
        ratified switch rule (demote)."""

        if not self.is_current:
            return
        self.is_current = False
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            AcademicYearUpdated(
                aggregate_id=str(self.id),
                aggregate_type="AcademicYear",
                academic_year_id=str(self.id),
                tenant_id=self.tenant_id,
                name=self.name,
                start_date=self.start_date,
                end_date=self.end_date,
                status=self.status.name,
                is_current=self.is_current,
            )
        )

    @property
    def is_active(self) -> bool:
        """Lifecycle projection: ACTIVE <-> INACTIVE ONLY (ADR-038 §5
        — no status machine)."""
        return self.status is AcademicYearStatus.ACTIVE