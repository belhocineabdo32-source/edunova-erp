from __future__ import annotations

from enum import Enum


class ApplicantGender(str, Enum):
    """Gender captured at intake — ACT-01 (OWNER DECISION 1).

    **The two labels are the live PG ``gender`` enum verbatim** (MALE/FEMALE,
    ADR-037 §5 / R-8). They are re-declared here rather than imported because
    no module under ``app/domains/admission/`` imports the Student BC — E-1
    and ADR-033 §4 keep the contexts apart, and a test asserts it. This is the
    same re-declaration ``app/schemas/guardian.py`` makes for
    ``guardianrelationship``: one token set, restated per layer, never a
    second source of truth. The translation to the Student BC's own ``Gender``
    happens in ``app.infrastructure.integration`` — outside both contexts —
    and nowhere else.

    **Why Admission captures it at all.** ``students.gender`` is NOT NULL with
    exactly these two labels, so a Student cannot be materialized without it;
    Admission is now the single operational intake (ACT-01), so intake is the
    only place the value can honestly come from. It is captured, never
    derived: the ratified import mapping is explicit that an unknown source
    value becomes ``MANUAL_REVIEW`` and *"Do **NOT** silently fabricate a
    gender value"*
    (``EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_RATIFICATION.md`` §4).

    **Why it is optional on the aggregate.** Admission requests created before
    ACT-01 carry no gender and are not backfilled (OWNER DECISION 3 — "Do not
    silently mutate old records. Do not run a bulk data backfill"). Absence is
    therefore a real, legal state that blocks *materialization* — it does not
    block confirmation, and it is never resolved by choosing a default.
    """

    MALE = "MALE"
    FEMALE = "FEMALE"
