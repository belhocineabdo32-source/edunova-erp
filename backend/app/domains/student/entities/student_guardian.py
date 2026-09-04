from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.guard import Guard
from app.domains.student.events.guardian_linked_to_student import (
    GuardianLinkedToStudent,
)
from app.domains.student.events.guardian_unlinked_from_student import (
    GuardianUnlinkedFromStudent,
)
from app.domains.student.identifiers import StudentGuardianId
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship,
)


@dataclass(kw_only=True)
class StudentGuardian(AggregateRoot[StudentGuardianId]):
    """One student-to-guardian association — **ADR-037 §18.5 table (2)**,
    table ``student_guardians``.

    §18.2 ruling 2: *"The relationship is a link table,
    ``student_guardians`` — **never a ``parent_id`` column**. Student N..M
    Guardian, both directions representable, the relationship kind carried
    on the link."* §18.6 gives the reason, quoting T1 through Product
    Truth §4.1: a column "cannot express two guardians for one student or
    one guardian for many students", so *"the link table is not one option
    among two, it is the only representable shape"*. A ``parent_id``,
    ``guardian_id`` or ``family_id`` column on ``students`` is forbidden.

    **The link is optional** (§18.2 ruling 3): a student with no guardian
    row is valid — adult learners may have none — and §18.10 item 3
    leaves *whether* a student must have a guardian undecided, so nothing
    here or upstream makes one mandatory, not even for minors.

    **One link per pair.** ``uq_student_guardian_pair`` is
    ``UNIQUE(tenant_id, student_id, guardian_id)``: §18.5 — "the
    relationship kind is an *attribute* of the pair, not part of its
    key — the same person is not simultaneously father and mother of one
    student". A mis-entered ``relationship`` is corrected by UPDATE on
    this row, which is why the link carries a ``version`` (ADR-028 P4)
    and never a second row.

    **Nothing ranks the links of one student.** No ``is_primary``, no
    ``is_emergency_contact``, no ``can_pick_up``, no ``custody_status``
    and no ordering column (§18.5, §18.10 item 4) — which of several
    guardians is contacted first is a process nobody has documented.

    **Siblings are derived from this table, never stored.** §18.6: a read
    over ``student_guardians`` for the students sharing a ``guardian_id``
    within the tenant. No ``Sibling`` entity, no ``siblings`` table, no
    ``family_id``, no stored count and no cached list (OD-3 point 3), and
    §18.8 keeps every one of those names forbidden.

    **No financial meaning** (§18.7): a structural relationship between
    people carries none until a financial rule is written. No
    ``payer_id``, ``is_payer``, ``billing_*``, ``account_*``, ``balance``
    or ``discount_*`` on this row, and no family invoice or sibling
    discount anywhere behind it.

    ``created_by`` is the ambient ICurrentUser identity, capture-only and
    empty-safe. Both sides carry ``tenant_id``, so a cross-tenant link is
    impossible by construction (§18.9).
    """

    tenant_id: str
    student_id: str
    guardian_id: str
    relationship: GuardianRelationship
    created_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def link(
        *,
        tenant_id: str,
        student_id: str,
        guardian_id: str,
        relationship: GuardianRelationship,
        created_by: str | None = None,
        student_guardian_id: StudentGuardianId | None = None,
    ) -> "StudentGuardian":
        """``LinkGuardianToStudent`` (§18.8 — released command name).

        Guards are the minimum the authorized column set implies: a link
        belongs to a tenant and names both sides and the kind. That both
        sides *exist* and belong to this tenant is checked by the
        application layer against the two repositories (404 parity), and
        that the pair is not already linked is checked there too (409) —
        dual-enforced by ``uq_student_guardian_pair``.
        """
        Guard.against_empty(tenant_id, "tenant_id")
        Guard.against_empty(student_id, "student_id")
        Guard.against_empty(guardian_id, "guardian_id")
        if not isinstance(relationship, GuardianRelationship):
            relationship = GuardianRelationship(relationship)
        now = datetime.now(UTC)
        link = StudentGuardian(
            id=student_guardian_id or StudentGuardianId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            student_id=student_id,
            guardian_id=guardian_id,
            relationship=relationship,
            created_by=created_by,
            created_at=now,
            updated_at=now,
        )
        link.record_event(
            GuardianLinkedToStudent(
                aggregate_id=str(link.id),
                aggregate_type="StudentGuardian",
                student_guardian_id=str(link.id),
                tenant_id=tenant_id,
                student_id=student_id,
                guardian_id=guardian_id,
                relationship=relationship.value,
            )
        )
        return link

    def change_relationship(self, relationship: GuardianRelationship) -> None:
        """Correct a mis-entered ``relationship`` on an existing link.

        §18.5 authorizes exactly this and says why the link has a
        ``version``: *"a mis-entered ``relationship`` is corrected by
        UPDATE, so P4 applies"*. The pair is the key, so the correction
        never becomes a second row.

        Not a released command of its own — §18.8 releases four, and this
        is the field-edit half of ``LinkGuardianToStudent``: linking a
        pair that is already linked with a different kind is a
        correction, not a duplicate. It is eventless for the same reason
        a cancelled placement test is (ADR-033 §20.6 precedent): §18.8's
        released list is complete, and a ``GuardianRelationshipChanged``
        event is not on it.
        """
        if not isinstance(relationship, GuardianRelationship):
            relationship = GuardianRelationship(relationship)
        self.relationship = relationship
        self.updated_at = datetime.now(UTC)
        self._increment_version()

    def unlink(self) -> None:
        """``UnlinkGuardianFromStudent`` (§18.8 — released command name).

        Records the event; the row itself is removed by the repository.
        §18.5: unlink "is a physical DELETE of the link row … the only
        physical delete this amendment authorizes, and it removes an
        *association*, never a person: the ``guardians`` row is
        retained". Soft delete is not available — ADR-028 P4 forbids
        ``deleted_at``/``was_deleted`` — and R-1's no-physical-delete
        ruling is about ``students``, not about an association row.

        **The guardian survives, always.** §18.10 item 2: no ``DELETE``
        on ``guardians``, no cascade, no orphan cleanup. Nothing in this
        method or downstream of its event removes a person.
        """
        self.record_event(
            GuardianUnlinkedFromStudent(
                aggregate_id=str(self.id),
                aggregate_type="StudentGuardian",
                student_guardian_id=str(self.id),
                tenant_id=self.tenant_id,
                student_id=self.student_id,
                guardian_id=self.guardian_id,
            )
        )
