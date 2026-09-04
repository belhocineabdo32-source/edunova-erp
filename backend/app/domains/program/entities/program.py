from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.program.events.program_created import ProgramCreated
from app.domains.program.events.program_deleted import ProgramDeleted
from app.domains.program.events.program_updated import ProgramUpdated
from app.domains.program.exceptions import InvalidProgramConfigurationError
from app.domains.program.value_objects.program_code import ProgramCode
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.identifier import ProgramId

# Ratified mutable attributes (ADR-031 §4.2 — legacy PUT parity surface).
# There is NO status field: production state is boolean ``is_active`` only
# (ADR-031 §5 — no status enum, no lifecycle transitions).
#
# ACT-23 adds exactly one member: ``requires_placement_test``. ADR-033 §20.8
# (Amendment A2) releases that single column out of the ADR-031 §9 Program
# vocabulary freeze and narrows ADR-044's re-affirmation identically. It is a
# plain boolean detail on the same footing as ``is_active`` — set and cleared
# by ``programs.update`` (§20.9), with no transition, no guard and no
# side effect.
_MUTABLE_DETAILS = frozenset(
    {
        "code",
        "name",
        "description",
        "display_order",
        "is_active",
        "requires_placement_test",
    }
)


@dataclass(kw_only=True)
class Program(AggregateRoot[ProgramId]):
    """Production-anchored Program aggregate (ADR-031 §4.2) — 1:1 with the
    live ``programs`` table. No invented concepts: no status enum, no levels[]
    embedding (Level is a separate aggregate — ADR-031 §4.1), no book
    packages / assessment plans (fabricated vocab — rejected).

    ACT-23 / ADR-033 §20.2: the aggregate may *declare* that the program
    requires a placement test. It declares **whether**, never **how** — the
    ``PlacementPolicy`` object §20.8 keeps forbidden is what would decide how,
    and deciding how belongs to Admission (§20.2), which owns the test record,
    the result and the gate. So this flag has no companion: no scoring, no
    band, no threshold, no level mapping and no fee lives on Program.
    """

    tenant_id: str
    code: ProgramCode
    name: str
    description: str | None = None
    display_order: int = 1
    is_active: bool = True
    # ACT-23 (ADR-033 §20.6): ``BOOLEAN NOT NULL DEFAULT false``. The default
    # is load-bearing, not cosmetic — defaulting to true would declare a
    # placement requirement for every program that exists and, once ACT-25
    # builds the gate, halt admissions across the board (plan ACT-23 field 15).
    requires_placement_test: bool = False
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        code: str,
        name: str,
        description: str | None = None,
        display_order: int = 1,
        is_active: bool = True,
        requires_placement_test: bool = False,
        program_id: ProgramId | None = None,
    ) -> Program:
        program = Program(
            id=program_id or ProgramId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            code=ProgramCode(code),
            name=name,
            description=description,
            display_order=display_order,
            is_active=is_active,
            requires_placement_test=requires_placement_test,
        )
        program.record_event(
            ProgramCreated(
                aggregate_id=str(program.id),
                aggregate_type="Program",
                program_id=program.id,
                tenant_id=tenant_id,
                code=program.code.value,
                name=name,
                description=description,
                display_order=display_order,
                is_active=is_active,
                requires_placement_test=requires_placement_test,
            )
        )
        return program

    def apply_update(self, changes: dict[str, Any]) -> None:
        """Ratified detail updates (ADR-031 §5 — PUT parity surface).
        ``is_active`` is a plain togglable field (legacy parity) — NOT a
        transition; there are no transitions (no status enum).

        ``requires_placement_test`` (ACT-23) behaves identically: setting or
        clearing it is a detail edit, and clearing it is deliberately not
        guarded. A placement record already taken lives in Admission and is
        never rewritten from here (ADR-033 §20.2) — the flag says what the
        program requires from now on, not what any past applicant did."""
        unknown = set(changes) - _MUTABLE_DETAILS
        if unknown:
            raise InvalidProgramConfigurationError(
                f"Unsupported program fields: {sorted(unknown)}"
            )
        changed: dict[str, tuple[Any, Any]] = {}
        for field_name, new_value in changes.items():
            if field_name == "code":
                new_value = ProgramCode(new_value).value
                old_value = self.code.value
            else:
                old_value = getattr(self, field_name)
            if old_value == new_value:
                continue
            if field_name == "code":
                self.code = ProgramCode(new_value)
            else:
                setattr(self, field_name, new_value)
            changed[field_name] = (old_value, new_value)
        if changed:
            self._increment_version()
            self.record_event(
                ProgramUpdated(
                    aggregate_id=str(self.id),
                    aggregate_type="Program",
                    program_id=self.id,
                    tenant_id=self.tenant_id,
                    changed=changed,
                )
            )

    def mark_deleted(self) -> None:
        """Delete flow (ADR-031 §4.5) — reference guard lives at the
        repository level (ConflictError → 409). No state restriction: a
        boolean ``is_active`` is not a deletable-state gate."""
        self._increment_version()
        self.record_event(
            ProgramDeleted(
                aggregate_id=str(self.id),
                aggregate_type="Program",
                program_id=self.id,
                tenant_id=self.tenant_id,
            )
        )