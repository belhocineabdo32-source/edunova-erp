from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.read_repository import IReadRepository
from app.domains.student.entities.student_guardian import StudentGuardian
from app.domains.student.identifiers import StudentGuardianId


class StudentGuardianRepository(
    IReadRepository[StudentGuardian, StudentGuardianId], ABC
):
    """``student_guardians`` contract — **ADR-037 §18.5 table (2)**.

    Tenant-scoped (§9/P3), commit-free, version-guarded (P4). Both sides
    of every row carry ``tenant_id``, so a cross-tenant link cannot be
    written or read (§18.9).

    **``remove`` exists here, and only here.** §18.5: unlink "is a
    physical DELETE of the link row … the only physical delete this
    amendment authorizes, and it removes an *association*, never a
    person: the ``guardians`` row is retained." Soft delete is not an
    option — ADR-028 P4 forbids ``deleted_at``/``was_deleted`` — and R-1's
    no-physical-delete ruling is about ``students``. Nothing on this port
    deletes a guardian: §18.10 item 2 refuses that, cascade included.

    **``update`` exists** because a mis-entered ``relationship`` is
    corrected in place (§18.5) — the pair is the key, so a correction is
    never a second row.

    **Both directions are reads on this port.** ``list_by_student``
    answers "who are this student's guardians" and ``list_by_guardian``
    answers "which students does this guardian stand for" — §18.2 ruling
    2 requires both to be representable, and a port with only the first
    would make one direction unreachable, which is exactly the failure a
    ``parent_id`` column would have caused.

    **``list_sibling_student_ids`` is the derivation, not a table.**
    §18.6: siblings are "a read over ``student_guardians`` — the students
    sharing a ``guardian_id`` within the tenant. No ``Sibling`` entity, no
    ``siblings`` table, no ``family_id``, no stored count, no cached
    sibling list." It returns ids, so nothing on this port is tempted to
    become a family read model, and it computes nothing else: no count is
    stored, no group is named, and no discount is derived from the result
    (§18.7 — the answer is structural, and OD-8 holds every financial
    consequence open).
    """

    @abstractmethod
    def add(self, link: StudentGuardian) -> None: ...

    @abstractmethod
    def update(self, link: StudentGuardian) -> None: ...

    @abstractmethod
    def remove(self, link: StudentGuardian) -> None:
        """Physical DELETE of the link row (§18.5) — the association ends,
        the ``guardians`` row is retained."""
        ...

    @abstractmethod
    def list_by_student(
        self, tenant_id: str, student_id: str
    ) -> list[StudentGuardian]: ...

    @abstractmethod
    def list_by_guardian(
        self, tenant_id: str, guardian_id: str
    ) -> list[StudentGuardian]: ...

    @abstractmethod
    def find_by_pair(
        self, tenant_id: str, student_id: str, guardian_id: str
    ) -> StudentGuardian | None:
        """The ``uq_student_guardian_pair`` probe — one link per
        ``(tenant_id, student_id, guardian_id)``."""
        ...

    @abstractmethod
    def list_sibling_student_ids(
        self, tenant_id: str, student_id: str
    ) -> list[str]:
        """Sibling derivation (§18.6): the other students sharing at least
        one ``guardian_id`` with this one, inside this tenant. The subject
        student is excluded, and no ``Sibling`` object is constructed."""
        ...
