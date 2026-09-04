from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class GuardianLinkedToStudent(DomainEvent):
    """**ADR-037 §18.8** — released event, published post-commit by the
    ``LinkGuardianToStudentHandler``.

    One association came into existence: this guardian is now recorded as
    the ``relationship`` of this student. Both ids and the tenant are on
    the payload, and nothing else — no guardian name, no student name, no
    ``is_primary`` and no ordinal (§18.10 item 4 leaves a primary
    guardian undecided, so there is no position to publish).

    **Catalog-only, zero subscribers** (§18.8), and the absence is
    load-bearing here: a subscriber that grouped invoices by the shared
    guardian would be the family-billing prototype §16.2 forbids in
    terms, and §18.7 discharges only blocker 1. Nothing downstream reacts
    to a link.
    """

    student_guardian_id: str
    tenant_id: str
    student_id: str
    guardian_id: str
    relationship: str
