from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from app.domains.admission.value_objects.admission_management_decision_value import (
    AdmissionManagementDecisionValue,
)
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.admission.value_objects.applicant_gender import ApplicantGender
from app.domains.admission.value_objects.guardian_relationship import (
    AdmissionGuardianRelationship,
)
from app.domains.admission.value_objects.placement_test_status import (
    PlacementTestStatus,
)


@dataclass(frozen=True)
class AdmissionRequestDTO:
    """Ratified read model (ADR-033 §5.2 — no version exposed at the API
    boundary; tenant_id carried on every DTO, ADR-027)."""

    id: str
    tenant_id: str
    first_name: str
    last_name: str
    program_id: str
    level_id: str
    status: AdmissionStatus
    email: str | None = None
    phone: str | None = None
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    # ACT-01 (OWNER DECISION 1) — the captured gender, or None for a request
    # that predates the capture. None is a fact about the record, not a gap to
    # be filled at the boundary: the DTO never substitutes a label.
    gender: ApplicantGender | None = None
    # ACT-27 (ADR-037 §18.6): the identity-only guardian reference. An id
    # and nothing more — no name, no phone, no composed guardian object.
    # R-4 forbids Admission from carrying guardian data as an entity, and a
    # DTO that composed the guardian in would be exactly that.
    guardian_id: str | None = None
    # ACT-01 (OWNER DECISION 2) — the captured relationship for the guardian
    # reference above. Read-only here as everywhere: an id and a label, still
    # no composed guardian object (R-4).
    guardian_relationship: AdmissionGuardianRelationship | None = None
    subject_id: str | None = None
    student_id: str | None = None
    enrollment_id: str | None = None
    # ACT-01 — the field names this request still owes before it can
    # materialize a Student, computed from the record and never stored. Empty
    # means ready (or already materialized). This exists so the operator is
    # TOLD what is missing instead of meeting a generic refusal: OWNER
    # DECISION 3 requires that "the UI/API must clearly identify which
    # required information is missing", and a UI cannot derive this list
    # without re-implementing the rule.
    missing_intake_data: tuple[str, ...] = ()
    # ACT-19 (ADR-033 §19.5): the current open follow-up date — a stored
    # projection of the latest contact attempt. Read-only out here: it is
    # written only by ScheduleContact/RecordContact, and a correction is a
    # new attempt, never an edit of this field.
    next_follow_up_date: date | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1


@dataclass(frozen=True)
class AdmissionNoteDTO:
    """Ratified read model (ADR-033 §5.3)."""

    id: str
    tenant_id: str
    admission_request_id: str
    content: str
    created_by: str | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class AdmissionStatusHistoryEntryDTO:
    """Read model for the append-only transition log (ADR-033 §19.5).

    No ``version`` — the table has none (§11 leaf precedent) — and no write
    counterpart: the log is read here and appended by the transition
    handlers, never updated or deleted."""

    id: str
    tenant_id: str
    admission_request_id: str
    to_status: AdmissionStatus
    changed_at: datetime
    from_status: AdmissionStatus | None = None
    changed_by: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class AdmissionContactAttemptDTO:
    """Read model for one appended contact attempt (ADR-033 §19.5).

    The field set is BR-105/109 exactly — no ``version`` (the table has
    none) and no write counterpart: an attempt is appended by
    ``ScheduleContact``/``RecordContact`` and never updated or deleted.
    ``result`` is None for a scheduled attempt that has not happened yet."""

    id: str
    tenant_id: str
    admission_request_id: str
    attempted_at: datetime
    attempted_by: str | None = None
    result: str | None = None
    notes: str | None = None
    next_follow_up_date: date | None = None


@dataclass(frozen=True)
class AdmissionManagementDecisionDTO:
    """Read model for one recorded management decision (ADR-033 §19.5).

    The field set is §19.5 exactly — no ``version`` (the table has none) and no
    write counterpart beyond the append: a decision is recorded by
    ``RecordManagementDecision`` and never updated or deleted, so the history
    stays complete (plan ACT-21 field 12).

    ``decision`` is the §19.5 value; ``program_id``/``level_id``/
    ``pending_demand_count`` are the demand context the decision answered,
    recorded as the decision's own inputs. There is no ``recommendation_id``
    because §19.8 refuses that table (plan ACT-21 field 13), and
    ``pending_demand_count`` is a point-in-time snapshot rather than a live
    figure — a count, carrying no threshold, label or advice."""

    id: str
    tenant_id: str
    admission_request_id: str
    decision: AdmissionManagementDecisionValue
    decided_at: datetime
    program_id: str
    level_id: str
    pending_demand_count: int
    decided_by: str | None = None
    rationale: str | None = None


@dataclass(frozen=True)
class PlacementTestDTO:
    """Read model for one placement test (ADR-033 §20.6 item 2, Amendment A2).

    The field set is §20.6's column table minus ``version``. The column exists
    on the table and the aggregate uses it, but no DTO carries it: ADR-028 P4
    keeps the ConcurrencyToken off the API boundary, and omitting it here means
    no response schema can leak it by accident.

    ``requires_flag_at_scheduling`` is exposed deliberately — it is *why* this
    test exists (§20.5 rule 2), and a reader who cannot see it would have to
    re-read today's Program flag to guess, which is the re-derivation the column
    was created to prevent.

    ``status`` is the ``placementteststatus`` label. Nothing derived rides along:
    no "passed", no "is_satisfied", no computed level — §20.7 gives ACT-25 the
    gate, and a boolean here would be that gate's answer computed in the wrong
    act. The applicant is reached through ``admission_request_id`` and never
    copied (R-4)."""

    id: str
    tenant_id: str
    admission_request_id: str
    program_id: str
    requires_flag_at_scheduling: bool
    status: PlacementTestStatus
    scheduled_date: date | None = None
    created_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True)
class PlacementResultDTO:
    """Read model for one placement result (ADR-033 §20.6 item 3).

    The field set is §20.6's column table minus ``version`` (P4, as above).

    ``recommended_level_id`` goes out exactly as it was recorded — never
    recomputed, and never replaced by the level of a later override. §20.6: an
    override "never rewrites ``recommended_level_id``; it is recorded *beside*
    it", and a read model that substituted the override would undo that ruling
    on the way out, leaving no evidence of what placement actually recommended.

    ``raw_outcome`` is free text, passed through verbatim: not parsed, not
    scored, not bucketed. There is no ``score``, ``band``, ``grade``,
    ``percentage`` or ``pass_fail`` field, and none may be added (§20.8
    forbidden vocabulary; §20.6 forbids the derivation that would fill them)."""

    id: str
    tenant_id: str
    placement_test_id: str
    recommended_level_id: str
    raw_outcome: str | None = None
    recorded_by: str | None = None
    recorded_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True)
class PlacementLevelOverrideDTO:
    """Read model for one management override (ADR-033 §20.6 item 4).

    The field set is §20.6's column table exactly — and no ``version``, because
    the row has none (append-only, never concurrently modified).

    Read-only by construction: the table is append-only and the repository
    exposes no update and no delete, so an override is recorded once and read
    back forever. The trail is returned unreduced — there is no "effective
    level" field, because picking a winner among several overrides is derivation
    (§20.6) and §20.10 item 5 has not ruled that a second override is even a
    legitimate operation."""

    id: str
    tenant_id: str
    placement_result_id: str
    overridden_to_level_id: str
    decided_at: datetime
    reason: str | None = None
    decided_by: str | None = None
    created_at: datetime | None = None