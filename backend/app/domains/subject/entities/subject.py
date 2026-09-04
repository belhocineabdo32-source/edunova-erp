from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.subject.events.subject_activated import SubjectActivated
from app.domains.subject.events.subject_created import SubjectCreated
from app.domains.subject.events.subject_deactivated import SubjectDeactivated
from app.domains.subject.events.subject_updated import SubjectUpdated
from app.domains.subject.identifiers import SubjectId


@dataclass(kw_only=True)
class Subject(AggregateRoot[SubjectId]):
    """Production-aligned Subject aggregate (ADR-036 §4) — 1:1 with the
    live ``subjects`` table.

    Tenant-by-construction: ``tenant_id`` on every row (ADR-027).
    Lifecycle (ADR-036 §5): ``is_active`` boolean ONLY — created active
    (legacy schema default); deactivate is the SOFT-TERMINAL replacement
    for delete (ADR-036 R-1); reactivate restores (legacy
    ``activate()`` parity). No status machine, no invented states.

    Reference-only anchor contract (ADR-036 §6): Enrollment (BCMP-002)
    and Group (BCMP-003) consume ``subjects.id`` identity-only — this
    aggregate never navigates nor writes enrollments/groups.
    """

    tenant_id: str
    code: str
    name: str
    # RATIFIED canonical Group-code Subject Token (2026-08-19) — e.g.
    # English -> EN. System-level, NOT tenant-configurable, distinct from
    # ``code`` (Subject.code != Subject.token); NULL = unresolved (Group
    # operational-code generation is rejected for such Subjects). Never
    # settable through the public create/update commands — only system
    # seed / migration populate it.
    token: str | None = None
    description: str | None = None
    display_order: int = 1
    color: str | None = None
    icon: str | None = None
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        code: str,
        name: str,
        token: str | None = None,
        description: str | None = None,
        display_order: int = 1,
        color: str | None = None,
        icon: str | None = None,
        subject_id: SubjectId | None = None,
    ) -> "Subject":
        """Create a subject (CreateSubject) — lands ``is_active=true``
        (legacy schema default). Uniqueness (code/name per school) is
        enforced at the application layer (409) and by the live PG unique
        constraints — dual enforcement (BCMP certified standard)."""

        final_id = subject_id or SubjectId(str(uuid.uuid4()))
        now = datetime.now(UTC)
        subject = Subject(
            id=final_id,
            tenant_id=tenant_id,
            code=code,
            name=name,
            token=token,
            description=description,
            display_order=display_order,
            color=color,
            icon=icon,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        subject.record_event(
            SubjectCreated(
                aggregate_id=str(subject.id),
                aggregate_type="Subject",
                subject_id=str(subject.id),
                tenant_id=tenant_id,
                code=code,
                name=name,
                description=description,
                display_order=display_order,
                color=color,
                icon=icon,
                is_active=True,
            )
        )
        return subject

    def update(
        self,
        *,
        code: str | None = None,
        name: str | None = None,
        description: str | None = None,
        display_order: int | None = None,
        color: str | None = None,
        icon: str | None = None,
    ) -> None:
        """Field edits (UpdateSubject — ADR-036 §5). ``is_active`` is
        NOT an update edge — deactivate/activate have their own
        transitions (SubjectDeactivated / SubjectActivated)."""

        if code is not None:
            self.code = code
        if name is not None:
            self.name = name
        if description is not None:
            self.description = description
        if display_order is not None:
            self.display_order = display_order
        if color is not None:
            self.color = color
        if icon is not None:
            self.icon = icon
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            SubjectUpdated(
                aggregate_id=str(self.id),
                aggregate_type="Subject",
                subject_id=str(self.id),
                tenant_id=self.tenant_id,
                code=self.code,
                name=self.name,
                description=self.description,
                display_order=self.display_order,
                color=self.color,
                icon=self.icon,
                is_active=self.is_active,
            )
        )

    def deactivate(self) -> None:
        """is_active true -> false — SOFT-TERMINAL (ADR-036 R-1: delete
        rejected; deactivation is the replacement). The reference guard
        (409 when referenced by any non-terminal Enrollment or any Group)
        is enforced at the application/repository layer (raw COUNT probe
        -> ConflictError)."""

        self.is_active = False
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            SubjectDeactivated(
                aggregate_id=str(self.id),
                aggregate_type="Subject",
                subject_id=str(self.id),
                tenant_id=self.tenant_id,
            )
        )

    def activate(self) -> None:
        """is_active false -> true — restore (legacy ``activate()``
        parity; always permitted, ADR-036 §5)."""

        self.is_active = True
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            SubjectActivated(
                aggregate_id=str(self.id),
                aggregate_type="Subject",
                subject_id=str(self.id),
                tenant_id=self.tenant_id,
            )
        )