from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.domains.admission.value_objects.admission_management_decision_value import (
    AdmissionManagementDecisionValue,
)

# BCMP-006 Admission schemas (ADR-033 §5.2/§5.3).
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client.
# * The ``version`` ConcurrencyToken is never exposed at the API boundary
#   (ADR-028 P4; attendance precedent).
# * Field shapes mirror the production ``students`` columns (applicant seed
#   parity — ADR-033 §5.2) and the ratified ``admission_notes.content``
#   bound (<= 2000).


class ApplicantGender(str, Enum):
    """PG name-token verbatim (R-8) — the live ``gender`` labels (ADR-037 §5).

    Re-declared at this layer exactly as ``app.schemas.guardian`` re-declares
    ``guardianrelationship``: one vocabulary, restated per layer, never a
    second source of truth. **Two labels and no third**: there is no
    ``UNKNOWN``, no ``UNSPECIFIED`` and no empty-string member, because a
    request that does not know the applicant's gender omits the field — it
    does not record a placeholder that would later be read as an answer.
    """

    MALE = "MALE"
    FEMALE = "FEMALE"


class ApplicantGuardianRelationship(str, Enum):
    """PG name-token verbatim (R-8) — the ``guardianrelationship`` labels of
    ADR-037 §18.5, Product Truth §4 verbatim. **Three labels; nothing else may
    be added to the type under this authorization.** No label is a rank
    (§18.10 item 4)."""

    FATHER = "FATHER"
    MOTHER = "MOTHER"
    OTHER = "OTHER"


class AdmissionRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    program_id: str
    level_id: str
    subject_id: str | None = None
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    # ACT-04 (P-07): capture-only Arabic identity, no auto-translation.
    first_name_ar: str | None = Field(default=None, max_length=100)
    last_name_ar: str | None = Field(default=None, max_length=100)
    # ACT-01 (OWNER DECISION 1): the gender the operator selected. Optional in
    # the SCHEMA and required by the FORM: a request may legitimately be typed
    # by an API client that has not got it yet, and the consequence is simply
    # that no Student can be materialized until it arrives — the refusal names
    # the field. Optional here is therefore never "defaulted later"; there is
    # no default to fall back to, at this layer or any other.
    gender: ApplicantGender | None = None
    guardian_name: str | None = Field(default=None, max_length=150)
    guardian_phone: str | None = Field(default=None, max_length=50)
    # ACT-27 (ADR-037 §18.6): the identity-only reference to a guardian the
    # operator SELECTED from a search (§18.10 item 1 — reuse is
    # operator-selected; no automatic match, no "same phone means same
    # guardian" inference). Optional: a request may reference a guardian,
    # type the free-text pair above, do both, or do neither, and the two are
    # never derived from one another. **This body cannot register a
    # guardian** — §18.10 item 9 leaves that undecided, so only an id is
    # accepted here and a guardian is created through the Students BC's own
    # surface or not at all.
    guardian_id: str | None = Field(default=None, max_length=36)
    # ACT-01 (OWNER DECISION 2): the relationship of the referenced guardian to
    # the applicant — ``father``/``mother``/``other``, and nothing else.
    # Meaningful only beside ``guardian_id``: ADR-037 §18.5 makes the
    # relationship an attribute of the (student, guardian) PAIR, so it does not
    # describe the free-text ``guardian_name``/``guardian_phone`` pair above,
    # which participates in no link (§18.6). The handler refuses a relationship
    # sent without a guardian rather than storing an orphan value.
    guardian_relationship: ApplicantGuardianRelationship | None = None
    student_id: str | None = None


class AdmissionRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    first_name: str
    last_name: str
    program_id: str
    level_id: str
    subject_id: str | None = None
    status: str
    email: str | None = None
    phone: str | None = None
    first_name_ar: str | None = None
    last_name_ar: str | None = None
    # ACT-01: the captured gender, echoed back as the label that was stored.
    # NULL means the request predates ACT-01 or was created without it — it
    # never means MALE, and ``missing_intake_data`` below says so explicitly.
    gender: ApplicantGender | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    # ACT-27: the reference, returned as an id and nothing else. The
    # guardian's name and phone are read from the Students BC through
    # ``GET /guardians/{id}``; composing them in here would make Admission
    # carry guardian data, which ADR-033 R-4 forbids.
    guardian_id: str | None = None
    # ACT-01: the relationship recorded for that reference.
    guardian_relationship: ApplicantGuardianRelationship | None = None
    student_id: str | None = None
    # ACT-05: read-only forward reference to the produced enrollment.
    enrollment_id: str | None = None
    # ACT-01 (OWNER DECISION 3): the field names this request still owes before
    # it can materialize a Student — derived from the record on every read,
    # never stored and never a status. Empty means ready, or already
    # materialized. It exists so the UI can *name* what is missing instead of
    # presenting a generic refusal, which is the difference between an operator
    # supplying the gender and an operator inventing one.
    missing_intake_data: list[str] = Field(default_factory=list)
    # ACT-19 (ADR-033 §19.5): the current open follow-up date — the stored
    # projection of the latest contact attempt. Response-only: it is never
    # accepted on any admission body (``AdmissionRequestCreate`` and
    # ``AdmissionTransitionCreate`` both forbid extras), because only
    # ``ScheduleContact`` and ``RecordContact`` may write it and a correction
    # is a new attempt rather than an edit.
    next_follow_up_date: date | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class EnrollmentConfirmationCreate(BaseModel):
    """ADR-033 §8 intake — the enrollment row is created through the
    Enrollment BC's OWN surface; Admission never writes it (E-1).

    **ACT-22 restores the documented ordering**, and the body is where that
    shows: an empty body is now the ordinary request. Admission already knows
    the program, the level and — when the request captured them — the subject
    and the student, so a caller asserts nothing about the enrollment it is
    asking for.

    * ``enrollment_id`` — omit it to *request* an enrollment (the documented
      direction: Admission requests, Enrollment creates). Supply it to
      *confirm* one that already exists, which is the pre-ACT-22 intake, kept
      working deliberately (field 12).
    * ``subject_id`` — only for a request whose ``subject_id`` is NULL, since
      the Enrollment BC requires a subject. Rejected alongside
      ``enrollment_id`` by the handler (400): an existing enrollment already
      has its own, and Admission does not get to restate it. The rule lives in
      the handler rather than in a schema validator so that it holds for every
      caller of the command, not only the ones arriving over HTTP.
    * ``student_id`` — the student the enrollment is for. Empty-safe when the
      request captured one, which after ACT-01 is the normal case: confirmation
      materialized the Student through the Student BC's own surface and
      recorded it here, so the receptionist enrolls with an empty body and
      never searches the Students dataset. It is required only for a request
      that has no Student on record — a pre-ACT-01 confirmation, or one whose
      enrollment is being confirmed for a student registered by hand. Admission
      still writes no ``students`` row itself (§4): the row comes from
      ``StudentIntakePort``, never from this router.

    A value that contradicts what the request captured is refused rather than
    substituted (Registration UX-01 D1), so this body can narrow a missing
    input but never override a recorded one.
    """

    model_config = ConfigDict(extra="forbid")

    enrollment_id: str | None = None
    student_id: str | None = None
    subject_id: str | None = None


class StudentMaterializationCreate(BaseModel):
    """ACT-01 — ``POST /admission-requests/{id}/student`` (OWNER DECISION 3).

    **An empty body is the ordinary request.** A request captured through the
    ACT-01 intake already holds everything needed, so the caller asserts
    nothing and the endpoint is idempotent: sent twice, the second call returns
    the same request with the same Student.

    **The two fields are the missing-data path and nothing else.** They exist
    for requests confirmed before ACT-01, whose gender was never captured:
    OWNER DECISION 3 forbids backfilling them and requires that an operator
    supply the data instead, per record. So a value sent here is *recorded on
    the admission request* as well as used — the Student's gender always traces
    to the Admission row it came from, and ``missing_intake_data`` empties
    because the record changed.

    A value that CONTRADICTS one the request already captured is refused, never
    substituted (Registration UX-01 D1), and a ``guardian_relationship`` sent
    for a request that references no guardian is refused as well — the
    relationship describes the (student, guardian) pair (ADR-037 §18.5), and
    there is no pair.

    Omitting a field the request still needs is **not** an instruction to
    choose one: the refusal names the field.
    """

    model_config = ConfigDict(extra="forbid")

    gender: ApplicantGender | None = None
    guardian_relationship: ApplicantGuardianRelationship | None = None


class AdmissionNoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=2000)


class AdmissionNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    admission_request_id: str
    content: str
    created_by: str | None = None
    created_at: datetime | None = None


class AdmissionTransitionCreate(BaseModel):
    """Body for the ADR-033 §19.4 transition routes (queue-for-follow-up,
    confirm, defer, decline).

    Only ``reason`` is accepted, and it is optional: the target state is
    fixed by the route, the actor is the ambient ICurrentUser, and the
    timestamp is the server's. ``extra="forbid"`` so a client cannot smuggle
    a target status, a follow-up date (ACT-19) or a placement flag (§19.8
    — placement is not authorized) through this body.

    ``reason`` is stored on the append-only history record, never on the
    request: a reason is a property of the transition that happened, and the
    history is never rewritten (§19.5)."""

    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(default=None, max_length=500)


class AdmissionStatusHistoryResponse(BaseModel):
    """Read model for one permanent transition record (ADR-033 §19.5).

    Response-only — the log has no create, update or delete surface. Status
    tokens serialize verbatim; ``school_id`` mirrors ``tenant_id`` (ADR-027);
    the table has no ``version`` to expose."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    admission_request_id: str
    from_status: str | None = None
    to_status: str
    changed_by: str | None = None
    changed_at: datetime
    reason: str | None = None


class AdmissionContactScheduleCreate(BaseModel):
    """Body for ``POST .../schedule-contact`` (ADR-033 §19.4 —
    ``ScheduleContact``: "a scheduled date is required; creates the attempt
    record").

    ``next_follow_up_date`` is required, which is what makes the §19.4
    requirement a 422 at the boundary rather than a domain error. ``notes``
    mirrors the ratified ``admission_notes.content`` bound; it is the
    attempt's own free text and does **not** create an admission note — an
    attempt is not a note (ACT-18 field 14).

    ``extra="forbid"`` so a client cannot smuggle ``result`` (the contact has
    not happened yet), ``attempted_at`` (server-generated, so an append-only
    row cannot be backdated), ``attempted_by`` (the ambient ICurrentUser) or
    any reminder/task field (§19.6 — those terms stay forbidden)."""

    model_config = ConfigDict(extra="forbid")

    next_follow_up_date: date
    notes: str | None = Field(default=None, max_length=2000)


class AdmissionContactRecordCreate(BaseModel):
    """Body for ``POST .../record-contact`` (ADR-033 §19.4 —
    ``RecordContact``: "records date, user, result, notes, next follow-up
    (BR-105/109); append-only").

    ``result`` is required and free text: no vocabulary of result values is
    ratified anywhere, so none is invented here (the five recommendation
    labels are ACT-20's, not this route's). Its bound mirrors the ratified
    ``reason`` bound. ``next_follow_up_date`` is optional — a contact may
    conclude without another one.

    ``extra="forbid"``; ``attempted_at`` and ``attempted_by`` are the
    server's, as above."""

    model_config = ConfigDict(extra="forbid")

    result: str = Field(min_length=1, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)
    next_follow_up_date: date | None = None


class AdmissionManagementDecisionCreate(BaseModel):
    """Body for ``POST .../management-decisions`` (ADR-033 §19.5 — "``decision``
    (open_group / delay / reject / merge / open_multiple / split) ...
    **Recording a decision executes nothing**").

    ``decision`` is required and constrained to the authorized six by the
    domain enum, so an unauthorized label is a 422 at the boundary rather than
    a row with invented vocabulary (§19.6). ``rationale`` is optional because
    §19.5 makes the column nullable, and its bound mirrors the ratified
    ``reason`` bound.

    ``extra="forbid"`` so a client cannot smuggle:

    * ``program_id`` / ``level_id`` / ``pending_demand_count`` — the demand
      context is resolved server-side from the request and a COUNT, so the
      snapshot on the row is a fact rather than a client's claim;
    * ``recommendation_id`` — §19.8 refuses the recommendation table, so there
      is nothing to reference (plan ACT-21 field 13);
    * ``decided_at`` (server-generated, so an append-only row cannot be
      backdated) or ``decided_by`` (the ambient ICurrentUser);
    * ``group_id``, ``status`` or any execute/apply flag — recording a decision
      executes nothing, so there is no side effect to opt into;
    * any approval, queue, task or reminder field — §19.6 keeps those terms
      forbidden and an approval queue is GOV-07."""

    model_config = ConfigDict(extra="forbid")

    decision: AdmissionManagementDecisionValue
    rationale: str | None = Field(default=None, max_length=500)


class AdmissionManagementDecisionResponse(BaseModel):
    """Read model for one recorded management decision (ADR-033 §19.5).

    Response-only: the table is append-only, so there is no update and no
    delete surface to expose — a superseded decision stays in the history
    beside the one that replaced it (plan ACT-21 field 12). ``school_id``
    mirrors ``tenant_id`` (ADR-027) and the table has no ``version`` to expose.

    ``decision`` serializes as its authorized string value.
    ``pending_demand_count`` is the point-in-time snapshot the decision was
    taken against, not a live figure — a count, with no threshold, label or
    advice attached, because §19.8 leaves demand aggregation to ACT-20.

    Ten fields — the §19.5 set exactly. An eleventh would be a field §19.5
    does not authorize."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    admission_request_id: str
    decision: str
    decided_by: str | None = None
    decided_at: datetime
    rationale: str | None = None
    program_id: str
    level_id: str
    pending_demand_count: int


class AdmissionContactAttemptResponse(BaseModel):
    """Read model for one appended contact attempt (ADR-033 §19.5, BR-105/109).

    Response-only: the table is append-only, so there is no update and no
    delete surface to expose. ``school_id`` mirrors ``tenant_id`` (ADR-027)
    and the table has no ``version`` to expose. ``result`` is null on a
    scheduled attempt that has not happened yet.

    Eight fields — the BR-105/109 set exactly. A ninth would be a field
    §19.5 does not authorize."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    admission_request_id: str
    attempted_at: datetime
    attempted_by: str | None = None
    result: str | None = None
    notes: str | None = None
    next_follow_up_date: date | None = None


# ---------------------------------------------------------------------------
# ACT-24 — placement test, result and recommended level (ADR-033 §20.6,
# Amendment A2). Three write bodies, three read models, and no score/band/grade
# field on any of them: §20.6 rules that "no derivation logic may be written —
# not a band table, not a threshold constant, not a mapping function, not a
# default", and a numeric input at the boundary is the first half of a mapping.
# ---------------------------------------------------------------------------


class PlacementTestCreate(BaseModel):
    """Body for ``POST /admission-requests/{id}/placement-tests``
    (ADR-033 §20.6 item 2).

    One optional field. ``scheduled_date`` is nullable in §20.6 and has no
    default here: a test may be recorded as taken without a date on file, and
    inventing "today" would assert a scheduling fact nobody stated.

    ``extra="forbid"`` so a client cannot smuggle:

    * ``program_id`` — read off the request, so the anchor cannot disagree with
      the applicant's own program;
    * ``requires_flag_at_scheduling`` — resolved server-side from the Program at
      scheduling time and then recorded (§20.5 rules 1 and 2); a client-supplied
      value would let the caller write its own audit trail;
    * ``status`` — every test starts SCHEDULED, and COMPLETED is reached only by
      recording a result;
    * ``version`` (ADR-028 P4), ``created_by`` (the ambient ICurrentUser);
    * ``score``, ``band``, ``grade``, ``mark``, ``threshold``, ``level_id`` or
      any mapping field — scoring is undecided (§20.10 item 2) and the
      recommended level belongs to the *result*, entered by a human;
    * ``retake`` or any re-evaluation flag — forbidden vocabulary (§20.8)."""

    model_config = ConfigDict(extra="forbid")

    scheduled_date: date | None = None


class PlacementTestResponse(BaseModel):
    """Read model for one placement test (ADR-033 §20.6 item 2).

    Ten fields — the eleven authorized columns minus ``version`` (ADR-028 P4).
    ``school_id`` mirrors ``tenant_id`` (ADR-027). ``status`` serializes as one
    of the three authorized labels.

    ``requires_flag_at_scheduling`` is the flag that was true at scheduling
    time, not a live read of the Program (§20.5 rules 2 and 4) — the two may
    legitimately disagree and neither overrides the other. No satisfaction or
    "placement required" field is computed from either: the gate is a
    precondition of Confirm (§20.7), not a property of this row.

    There is deliberately no ``applicant`` block: the applicant is reached
    through ``admission_request_id`` and never copied (R-4, §20.6)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    admission_request_id: str
    program_id: str
    requires_flag_at_scheduling: bool
    status: str
    scheduled_date: date | None = None
    created_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class PlacementResultCreate(BaseModel):
    """Body for ``POST /placement-tests/{id}/result`` (ADR-033 §20.6 item 3).

    Two fields, and the shape is the ruling: "``recommended_level_id`` is chosen
    by whoever records the result, ``raw_outcome`` is free text beside it, and
    **no derivation logic may be written**".

    So ``recommended_level_id`` is **required** — it is the human judgment this
    row exists to record, and there is no default level to fall back on when it
    is absent (§20.6 forbids one explicitly). ``raw_outcome`` is optional free
    text, bounded at the ratified 2000, and is never parsed: "**Not a score, not
    a grade, not a band**".

    ``extra="forbid"`` so a client cannot smuggle:

    * ``score``, ``band``, ``grade``, ``mark``, ``points``, ``percentage`` or
      ``threshold`` — §20.10 item 2 leaves scoring undecided and §20.8 keeps
      ``placement_score`` / ``placement_band`` / ``placement_grade`` forbidden;
    * ``derived_level_id``, ``computed_level_id`` or any mapping field — a level
      that arrived derived would defeat the ruling even though nothing in this
      codebase derived it;
    * ``version`` (ADR-028 P4), ``recorded_at`` (server-generated, so the row
      cannot be backdated), ``recorded_by`` (the ambient ICurrentUser);
    * ``status`` — the test is completed by the act of recording, not by a flag;
    * ``enroll``, ``apply_level``, ``group_id`` or any execute flag — a result
      mutates no enrollment (ACT-24 field 12), so there is no side effect to opt
      into;
    * ``fee``, ``price`` or ``amount`` — no money anywhere in ACT-24 (field 14).
    """

    model_config = ConfigDict(extra="forbid")

    recommended_level_id: str = Field(min_length=1)
    raw_outcome: str | None = Field(default=None, max_length=2000)


class PlacementResultResponse(BaseModel):
    """Read model for one placement result (ADR-033 §20.6 item 3).

    Nine fields — the ten authorized columns minus ``version`` (ADR-028 P4).
    ``school_id`` mirrors ``tenant_id`` (ADR-027).

    ``recommended_level_id`` is returned exactly as recorded. It is **not**
    replaced by the level of any later override: an override is recorded beside
    the recommendation, never over it (§20.6), and folding it in here would erase
    what placement actually recommended. Overrides are read from their own
    endpoint.

    Advisory by construction: there is no ``applied``, ``effective_level_id`` or
    ``enrollment_id`` field, because OD-2 makes the recommendation advice and
    E-1 forbids Admission to touch enrollment at all."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    placement_test_id: str
    recommended_level_id: str
    raw_outcome: str | None = None
    recorded_by: str | None = None
    recorded_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class PlacementLevelOverrideCreate(BaseModel):
    """Body for ``POST /placement-results/{id}/level-overrides``
    (ADR-033 §20.6 item 4).

    Two fields. ``overridden_to_level_id`` is required — an override with no
    level is not an override — and ``reason`` is optional free text at the
    ratified 2000 bound, because §20.6 makes the column nullable.

    ``extra="forbid"`` so a client cannot smuggle:

    * ``recommended_level_id`` — the recommendation is not an input to its own
      override, and accepting it here would offer a caller the diff §20.6
      forbids: "an override never rewrites ``recommended_level_id``; it is
      recorded *beside* it";
    * ``decided_at`` (server-generated, so an append-only row cannot be
      backdated) or ``decided_by`` (the ambient ICurrentUser);
    * ``enroll``, ``apply``, ``group_id``, ``enrollment_id`` or any execute flag
      — an override enrolls nobody and moves no existing enrollment (field 14,
      E-1);
    * ``score``, ``band``, ``grade`` or ``threshold`` (§20.8, §20.10 item 2);
    * ``overrides_override_id`` or any supersession pointer — §20.10 item 5 has
      not ruled whether an override may itself be overridden, so no field
      asserts that it may."""

    model_config = ConfigDict(extra="forbid")

    overridden_to_level_id: str = Field(min_length=1)
    reason: str | None = Field(default=None, max_length=2000)


class PlacementLevelOverrideResponse(BaseModel):
    """Read model for one recorded level override (ADR-033 §20.6 item 4).

    Eight fields — the authorized set exactly, and no ``version``, because the
    append-only table has no such column. ``school_id`` mirrors ``tenant_id``
    (ADR-027).

    Response-only, and that is the enforcement: "**No UPDATE and no DELETE path
    may exist at any layer**". There is no update schema and no delete surface
    to expose, so a superseded override stays visible beside the one that
    followed it. ACT-24 field 15 names an UPDATE/DELETE path here as the thing
    that destroys OD-2's audit trail.

    The recommended level is deliberately absent: this row stands beside the
    recommendation rather than replacing it, and a payload carrying both would
    read as a diff to apply."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    placement_result_id: str
    overridden_to_level_id: str
    decided_at: datetime
    reason: str | None = None
    decided_by: str | None = None
    created_at: datetime | None = None