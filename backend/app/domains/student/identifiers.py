from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class StudentId(Identifier[str]):
    """Strongly typed student identifier (ADR-037 §4).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (BCMP-006/007/008/009 precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "StudentId")
        super().__init__(value)


class GuardianId(Identifier[str]):
    """Strongly typed guardian identifier — **ADR-037 §18.5 table (1)**,
    ``guardians.id``, released as vocabulary by §18.8 (``GuardianId`` —
    "StronglyTypedId (ADR-024)").

    Guardian identity is owned by the **Students BC** (§18.2 ruling,
    option (b)); this identifier therefore lives beside ``StudentId``
    rather than in a Guardian BC that §18.3 fact 4 refuses to admit —
    the ``information_schema`` probe for ``%guardian%``/``%person%``/
    ``%parent%``/``%family%`` returns zero, so there is no surface to
    discover.
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "GuardianId")
        super().__init__(value)


class StudentGuardianId(Identifier[str]):
    """Strongly typed identifier of one **link row** — ADR-037 §18.5
    table (2), ``student_guardians.id``.

    Named from the released table token ``student_guardians`` (§18.8) so
    that no new noun is coined for the association: §18.8 forbids
    ``Parent``/``parents``/``ParentStudent`` as entity or table names and
    releases exactly ``student_guardians``, so the singular of that token
    is the conservative name. It identifies the *association*, never a
    person — the person is ``GuardianId``.
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "StudentGuardianId")
        super().__init__(value)
