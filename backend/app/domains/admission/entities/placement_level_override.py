from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.admission.exceptions import InvalidAdmissionConfigurationError
from app.domains.admission.identifiers import PlacementLevelOverrideId
from app.domains.shared.entity import Entity

# §20.6 fixes the column at ``String(2000)`` — same width as ``raw_outcome``,
# mirrored rather than invented.
_REASON_MAX = 2000


@dataclass(kw_only=True)
class PlacementLevelOverride(Entity[PlacementLevelOverrideId]):
    """One management override of a recommended level — **ADR-033 §20.6
    (Amendment A2) item 4**, table
    ``admission_placement_level_overrides``, **append-only**.

    OD-2 rules that placement produces a recommended level and that management
    may override it. §20.6 rules exactly how:

        *No UPDATE and no DELETE path may exist at any layer ... An override
        never rewrites ``recommended_level_id``; it is recorded **beside** it.*

    Both halves are structural here:

    * **Beside, not over.** This entity holds ``placement_result_id`` and
      ``overridden_to_level_id``. It has no write access to the result and no
      code path that touches ``recommended_level_id`` — the recommendation
      stays exactly as recorded, and the override is a second fact readable
      next to it. Rewriting the recommendation would destroy the audit trail
      OD-2's "management may override" presumes (ACT-24 field 15).
    * **Append-only.** No mutators exist on this class, the repository contract
      exposes neither ``update`` nor ``remove``, there is no PATCH and no DELETE
      route, and the UI offers no edit control. A changed mind is a NEW row.
      §20.10 item 5 leaves it undecided whether overriding an override is
      legitimate, so nothing here or above presents it as an operation.

    Intentionally NOT an aggregate: §20.6 gives the table no ``version`` column,
    because an append-only log cannot be concurrently modified (the
    ``admission_notes`` / ``admission_management_decisions`` leaf precedent).

    ``reason`` is nullable because §20.6 says so — an override is valid without
    one, and a mandatory justification invents a rule the owner has not
    ratified. ``decided_by`` is the ambient ``ICurrentUser`` identity,
    empty-safe.

    Nothing here derives, and nothing here executes. The override records which
    level management chose; it does not enroll the applicant into it, create a
    group for it, or move any existing enrollment (E-1, and ACT-24 field 14).
    """

    tenant_id: str
    placement_result_id: str
    overridden_to_level_id: str
    decided_at: datetime
    reason: str | None = None
    decided_by: str | None = None
    created_at: datetime | None = None

    @staticmethod
    def record(
        *,
        tenant_id: str,
        placement_result_id: str,
        overridden_to_level_id: str,
        reason: str | None = None,
        decided_at: datetime | None = None,
        decided_by: str | None = None,
        override_id: PlacementLevelOverrideId | None = None,
    ) -> "PlacementLevelOverride":
        """``OverridePlacementLevel`` (§20.8 — released command name).

        The one authorized write, and it is an append. Guards are the minimum
        the ratified column set implies: an override must belong to a tenant,
        answer for a recorded result, and name the level management chose.

        Nothing validates whether the override was *justified* — that judgement
        is the human's, and §20.6 authorizes no rule to check it against.
        Notably, an override to the very level that was recommended is
        permitted: no source forbids it, and rejecting it would require
        comparing the two levels, which is a step toward the mapping logic
        §20.6 forbids.
        """
        if not tenant_id or not tenant_id.strip():
            raise InvalidAdmissionConfigurationError("tenant_id is required")
        if not placement_result_id or not placement_result_id.strip():
            raise InvalidAdmissionConfigurationError(
                "placement_result_id is required"
            )
        if not overridden_to_level_id or not overridden_to_level_id.strip():
            raise InvalidAdmissionConfigurationError(
                "overridden_to_level_id is required"
            )
        if reason is not None and len(reason) > _REASON_MAX:
            raise InvalidAdmissionConfigurationError(
                f"reason must be at most {_REASON_MAX} characters"
            )
        now = datetime.now(UTC)
        return PlacementLevelOverride(
            id=override_id or PlacementLevelOverrideId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            placement_result_id=placement_result_id,
            overridden_to_level_id=overridden_to_level_id,
            decided_at=decided_at or now,
            reason=reason,
            decided_by=decided_by,
            created_at=now,
        )
