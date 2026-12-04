from __future__ import annotations

from enum import Enum


class AdmissionGuardianRelationship(str, Enum):
    """The guardian relationship captured at intake — ACT-01 (OWNER
    DECISION 2).

    **Three labels, the ``guardianrelationship`` PG enum verbatim** (FATHER,
    MOTHER, OTHER — ADR-037 §18.5, Product Truth §4 *"father / mother /
    other"*). **Nothing else may be added to the type under this
    authorization**, and ACT-01 adds nothing: it captures one of the three
    that already exist. Re-declared rather than imported for the reason given
    in ``applicant_gender.py`` — Admission does not import the Student BC.

    **What it belongs to.** ``student_guardians.relationship`` is NOT NULL and
    ADR-037 §18.5 makes it *"an ATTRIBUTE of the pair, not part of its key"*.
    The pair is (student, guardian), so this value belongs beside
    ``AdmissionRequest.guardian_id`` — the structured reference — and **not**
    beside the free-text ``GuardianData`` pair, which mirrors two
    ``students`` columns and takes part in no link. That is why this act
    leaves ``GuardianData`` untouched: §18.6's rule that the two
    representations never synchronise in either direction is unchanged.

    **Optional for the same reason as gender**, and it gates only the
    structured link: a request that names no ``guardian_id`` needs no
    relationship, and one that names a guardian but no relationship
    materializes the Student and reports the missing link input rather than
    guessing ``OTHER``.
    """

    FATHER = "FATHER"
    MOTHER = "MOTHER"
    OTHER = "OTHER"
