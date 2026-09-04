from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class GuardianUpdated(DomainEvent):
    """**ADR-037 §18.8** — released event, published post-commit by the
    ``UpdateGuardianHandler``.

    Field edits on an existing guardian: ``full_name``, ``full_name_ar``
    and ``phone`` — the three editable columns §18.5 authorizes.
    ``full_name_ar`` is independent of ``full_name``: P-07 forbids
    transliteration and auto-fill in either direction, so an update to
    one never touches the other.

    Catalog-only — zero subscribers (§18.8). In particular **nothing
    subscribes in order to write back to ``students.guardian_name`` or
    ``students.guardian_phone``**: §18.6 rules that "no code may
    synchronise the two in either direction — neither a trigger, nor a
    mapper side effect, nor a backfill", and a subscriber on this event
    would be exactly that.
    """

    guardian_id: str
    tenant_id: str
    full_name: str
    full_name_ar: str | None = None
    phone: str | None = None
