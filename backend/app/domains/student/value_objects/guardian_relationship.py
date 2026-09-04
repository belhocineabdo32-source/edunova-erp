from __future__ import annotations

from enum import Enum


class GuardianRelationship(str, Enum):
    """The authorized guardian-relationship vocabulary — **ADR-037 §18.5**
    table (2), the ``student_guardians.relationship`` column:

        PG enum ``guardianrelationship`` NOT NULL — labels ``FATHER``,
        ``MOTHER``, ``OTHER``, **verbatim from Product Truth §4**
        (*"father / mother / other"*, restated in OD-3 point 2). **Three
        labels; nothing else may be added to the type under this
        authorization.**

    §18.8 releases exactly these three tokens. The enum type name is
    lower-cased (``guardianrelationship``) to match ``studentstatus``,
    ``admissionstatus``, ``placementteststatus`` and every other PG enum
    in the tree.

    **The relationship is an attribute of the pair, not part of its
    key.** §18.5 rules one link per ``(tenant_id, student_id,
    guardian_id)`` — ``uq_student_guardian_pair`` — "the same person is
    not simultaneously father and mother of one student". A mis-entered
    value is therefore corrected by UPDATE on the existing link row,
    which is why the link carries a ``version`` (ADR-028 P4).

    **Nothing ranks these labels.** ``FATHER`` is not a primary guardian
    and ``OTHER`` is not a fallback: §18.10 item 4 leaves a primary
    guardian, an emergency contact and pickup authority undecided, so no
    ordering, no default and no "first contacted" rule exists here or at
    any other layer. Nor does any label carry a financial meaning —
    §18.7 ships the party model with no payer field at all (E-14/OD-8).

    **``OTHER`` is not free text.** §18.5 authorizes three labels and no
    accompanying description column, so a grandparent and an uncle are
    both recorded as ``OTHER``. Growing a ``relationship_detail`` column
    would be the guardian machinery R-9 still forbids.
    """

    FATHER = "FATHER"
    MOTHER = "MOTHER"
    OTHER = "OTHER"

    @classmethod
    def from_pg(cls, value: str) -> "GuardianRelationship":
        """PG label -> member (name-token verbatim — the PG enum stores
        the member names; ADR-037 R-8 zero translation)."""
        return cls(value)
