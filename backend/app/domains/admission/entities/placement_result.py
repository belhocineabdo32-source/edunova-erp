from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.admission.exceptions import InvalidAdmissionConfigurationError
from app.domains.admission.identifiers import PlacementResultId
from app.domains.shared.aggregate_root import AggregateRoot

# §20.6 fixes the column at ``String(2000)``; the entity guard mirrors the
# ratified width rather than inventing a shorter business bound.
_RAW_OUTCOME_MAX = 2000


@dataclass(kw_only=True)
class PlacementResult(AggregateRoot[PlacementResultId]):
    """The outcome of one placement test — **ADR-033 §20.6 (Amendment A2)
    item 3**, table ``admission_placement_results``, **at most one row per
    test** (``uq_placement_result_per_test``).

    **The recommended level is entered, never computed.** This is §20.6's
    central ruling and the reason ACT-24 is unblocked at all:

        *No source defines a scoring band or a result-to-level mapping ... So
        ``recommended_level_id`` is chosen by whoever records the result,
        ``raw_outcome`` is free text beside it, and **no derivation logic may be
        written** — not a band table, not a threshold constant, not a mapping
        function, not a default.*

    So this class has no ``score``, no ``band``, no ``grade``, no threshold, no
    mapping and no default level. ``recommended_level_id`` is required because
    a result that recommends nothing is not a result; it is required as an
    *input*, never produced as an output. There is deliberately no method,
    classmethod or helper anywhere in this file that turns ``raw_outcome`` into
    a level — that absence is the acceptance criterion (ACT-24 field 12).

    ``raw_outcome`` is free text and nullable: "**Not a score, not a grade, not
    a band**" (§20.6). It is never parsed, compared, ranked or bucketed.

    **Recording a result mutates no enrollment.** The result holds no
    enrollment reference and no student reference; the applicant is reached
    through the test, and the test through the request (R-4 capture-only). The
    recommendation is advisory — acting on it is a separate human act in the
    domain that owns enrollment, and E-1 forbids Admission to write enrollment
    persistence at all.

    ``version`` exists because §20.6 tables it, and it is never exposed at the
    API boundary (ADR-028 P4). ACT-24 authorizes **no** command that revises a
    recorded result: the repository contract offers ``add`` and reads only, and
    an override is recorded beside the recommendation rather than over it
    (§20.6). A concurrent revision path would be the very rewrite that ruling
    forbids.
    """

    tenant_id: str
    placement_test_id: str
    recommended_level_id: str
    raw_outcome: str | None = None
    recorded_by: str | None = None
    recorded_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def record(
        *,
        tenant_id: str,
        placement_test_id: str,
        recommended_level_id: str,
        raw_outcome: str | None = None,
        recorded_by: str | None = None,
        recorded_at: datetime | None = None,
        result_id: PlacementResultId | None = None,
    ) -> "PlacementResult":
        """``RecordPlacementResult`` (§20.8 — released command name).

        Named ``record`` for the same reason ``AdmissionManagementDecision
        .record`` is: recording is the whole act. Completing the test is the
        only consequence, and it happens on the test aggregate in the same unit
        of work — nothing else follows.

        The guards check that the row is well-formed, and nothing else. Whether
        the recommended level *suits* the ``raw_outcome`` is not checkable here:
        judging that would require the mapping §20.6 forbids. Level existence
        and same-tenant ownership are probed at the application layer, the
        established ``_AdmissionReferenceValidator`` way (404 parity).
        """
        if not tenant_id or not tenant_id.strip():
            raise InvalidAdmissionConfigurationError("tenant_id is required")
        if not placement_test_id or not placement_test_id.strip():
            raise InvalidAdmissionConfigurationError(
                "placement_test_id is required"
            )
        if not recommended_level_id or not recommended_level_id.strip():
            # Required as an input. There is no default and no fallback: a
            # default level would be derivation by another name (§20.6).
            raise InvalidAdmissionConfigurationError(
                "recommended_level_id is required"
            )
        if raw_outcome is not None and len(raw_outcome) > _RAW_OUTCOME_MAX:
            raise InvalidAdmissionConfigurationError(
                f"raw_outcome must be at most {_RAW_OUTCOME_MAX} characters"
            )
        now = datetime.now(UTC)
        return PlacementResult(
            id=result_id or PlacementResultId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            placement_test_id=placement_test_id,
            recommended_level_id=recommended_level_id,
            raw_outcome=raw_outcome,
            recorded_by=recorded_by,
            recorded_at=recorded_at or now,
            created_at=now,
            updated_at=now,
        )
