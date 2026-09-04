from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class GuardianUnlinkedFromStudent(DomainEvent):
    """**ADR-037 §18.8** — released event, published post-commit by the
    ``UnlinkGuardianFromStudentHandler``.

    **An association ended; a person did not.** §18.5: unlink "is a
    physical DELETE of the link row … the only physical delete this
    amendment authorizes, and it removes an *association*, never a
    person: the ``guardians`` row is retained." §18.10 item 2 forbids
    guardian deletion outright — no ``DELETE`` on ``guardians``, no
    cascade from ``students``, no orphan cleanup — so this event must
    never be read as a deletion of the guardian, and nothing subscribes
    to it in order to clean one up.

    Nor is it a delete *permission*: §18.9 gates unlink with
    ``students.update``, "deliberately not a delete code — R-1's
    rejection of ``students.delete`` is not reopened".

    The link row is gone by the time this publishes, so the payload
    carries the identities the caller acted on rather than a row
    reference. Catalog-only — zero subscribers (§18.8).
    """

    student_guardian_id: str
    tenant_id: str
    student_id: str
    guardian_id: str
