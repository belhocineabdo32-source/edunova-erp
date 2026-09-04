from __future__ import annotations

from enum import Enum


class PlacementTestStatus(str, Enum):
    """The authorized placement-test status vocabulary — **ADR-033 §20.6**
    (Amendment A2), the ``admission_placement_tests`` row:

        ``status`` — new PG enum ``placementteststatus``
        (SCHEDULED / COMPLETED / CANCELLED). **Three states, linear, no
        branch; a placement test is not a workflow.**

    Three labels, quoted from that line, and §20.8 releases exactly these
    three. The enum name is lower-cased (``placementteststatus``) to match
    ``admissionstatus`` and every other PG enum in the tree.

    Linear means what it says: ``SCHEDULED`` is the only state a test is born
    in, and the two others are terminal. There is no re-open edge, no
    ``RESCHEDULED`` and no ``retake`` — §20.10 leaves retake semantics
    NOT_DECIDED and §20.8 keeps ``retake`` forbidden vocabulary, so a second
    attempt is not modelled here at all (it would be a second row, decided by
    a later act, not a transition on this one).

    Nothing derives from these labels. ``COMPLETED`` records that a result was
    recorded; it does not mean the applicant passed, was placed, or became
    enrollable. §20.6 rules the recommended level is entered rather than
    computed, so no member of this enum participates in any mapping, band or
    threshold — none of which exist.
    """

    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
