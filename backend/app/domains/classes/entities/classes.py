from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.classes.events.class_activated import ClassActivated
from app.domains.classes.events.class_created import ClassCreated
from app.domains.classes.events.class_deactivated import ClassDeactivated
from app.domains.classes.events.class_updated import ClassUpdated
from app.domains.classes.identifiers import ClassId
from app.domains.shared.aggregate_root import AggregateRoot


@dataclass(kw_only=True)
class Class(AggregateRoot[ClassId]):
    """Production-aligned Class aggregate (ADR-039 §4/§6) — 1:1 with the
    live ``classes`` catalog table (the 14 legacy stored columns;
    ``tenant_id`` + ``version`` additive — R-5).

    Tenant-by-construction: ``tenant_id`` on every row (ADR-027).
    Lifecycle (ADR-039 §5 R-07/R-7): ``is_active`` boolean ONLY — created
    active (legacy schema default); deactivation (``is_active=false`` via
    PUT) is the SOFT-TERMINAL replacement for delete (R-1 — physical
    DELETE rejected, 405 + permission removed); reactivation is
    unrestrained; ``inactive -> inactive`` edits are rejected (400 — no
    status machine). No status enum exists (R-8 — N/A; nothing mapped).

    ``program_id`` / ``academic_year_id`` are IDENTITY-ONLY anchors (R-9,
    ADR-039 §6 — Program + Academic Year identities; zero duplication of
    program/year data; no level/room/timetable vocabulary — OQ-3/9). The
    same-tenant existence parity probes (R-02/R-03 -> 404) live at the
    application/repository layer — this aggregate never navigates nor
    writes programs/academic_years (single-writer discipline).

    ``capacity`` (>=1, default 30) and ``display_order`` (>=1, default 1)
    are stored legacy-parity attributes — boundary-validated; NO capacity
    headcount rule (OQ-4), NO auto-close at year end (OQ-7 — the ADR-038
    R-3 close-guard stays a read-only consumer of this table).
    """

    tenant_id: str
    program_id: str
    academic_year_id: str
    code: str
    name: str
    description: str | None = None
    capacity: int = 30
    display_order: int = 1
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        program_id: str,
        academic_year_id: str,
        code: str,
        name: str,
        description: str | None = None,
        capacity: int = 30,
        display_order: int = 1,
        class_id: ClassId | None = None,
    ) -> "Class":
        """Create a class (CreateClass) — lands ``is_active=true``
        (legacy schema default; the create DTO carries no ``is_active``
        field — legacy ClassCreate parity). ``code`` uniqueness per
        school is enforced at the application layer (409) AND by the
        pre-existing live PG unique constraint ``uq_class_code_per_school``
        (R-01 — dual enforcement, DB half pre-solved, R-5 adds nothing).
        Program/academic-year same-tenant parity probes (404) happen at
        the application layer."""

        final_id = class_id or ClassId(str(uuid.uuid4()))
        now = datetime.now(UTC)
        entity = Class(
            id=final_id,
            tenant_id=tenant_id,
            program_id=program_id,
            academic_year_id=academic_year_id,
            code=code,
            name=name,
            description=description,
            capacity=capacity,
            display_order=display_order,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        entity.record_event(
            ClassCreated(
                aggregate_id=str(entity.id),
                aggregate_type="Class",
                class_id=str(entity.id),
                tenant_id=tenant_id,
                program_id=program_id,
                academic_year_id=academic_year_id,
                code=code,
                name=name,
                description=description,
                capacity=capacity,
                display_order=display_order,
                is_active=True,
            )
        )
        return entity

    def update(
        self,
        *,
        program_id: str | None = None,
        academic_year_id: str | None = None,
        code: str | None = None,
        name: str | None = None,
        description: str | None = None,
        capacity: int | None = None,
        display_order: int | None = None,
    ) -> None:
        """Field edits (UpdateClass — ADR-039 §5; re-pointing
        program/year re-probes existence at the application layer —
        R-08). ``is_active`` is NOT an update edge — deactivate/activate
        have their own transitions (ClassDeactivated / ClassActivated)."""

        if program_id is not None:
            self.program_id = program_id
        if academic_year_id is not None:
            self.academic_year_id = academic_year_id
        if code is not None:
            self.code = code
        if name is not None:
            self.name = name
        if description is not None:
            self.description = description
        if capacity is not None:
            self.capacity = capacity
        if display_order is not None:
            self.display_order = display_order
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            ClassUpdated(
                aggregate_id=str(self.id),
                aggregate_type="Class",
                class_id=str(self.id),
                tenant_id=self.tenant_id,
                program_id=self.program_id,
                academic_year_id=self.academic_year_id,
                code=self.code,
                name=self.name,
                description=self.description,
                capacity=self.capacity,
                display_order=self.display_order,
                is_active=self.is_active,
            )
        )

    def deactivate(self) -> None:
        """is_active true -> false — SOFT-TERMINAL (ADR-039 R-1: delete
        rejected; deactivation is the replacement). The delete-guard is
        STRUCTURAL: the close-guard registry is EMPTY today (E-2/E-10 —
        0 tables carry a ``class_id`` column schema-wide) and any future
        consumer is only legal via a ratified ADR (Constitution §2.3)
        which extends the registry at that moment; the repository's
        ``count_references`` probe enforces it (0 today)."""

        self.is_active = False
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            ClassDeactivated(
                aggregate_id=str(self.id),
                aggregate_type="Class",
                class_id=str(self.id),
                tenant_id=self.tenant_id,
            )
        )

    def activate(self) -> None:
        """is_active false -> true — restore (always permitted, ADR-039
        §5 R-07; no guard — reactivation is unrestrained)."""

        self.is_active = True
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            ClassActivated(
                aggregate_id=str(self.id),
                aggregate_type="Class",
                class_id=str(self.id),
                tenant_id=self.tenant_id,
            )
        )