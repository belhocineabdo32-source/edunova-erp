from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.guard import Guard
from app.domains.student.events.guardian_registered import GuardianRegistered
from app.domains.student.events.guardian_updated import GuardianUpdated
from app.domains.student.identifiers import GuardianId


@dataclass(kw_only=True)
class Guardian(AggregateRoot[GuardianId]):
    """One guardian — a person with a name and a phone — **ADR-037 §18.5
    table (1)**, table ``guardians``.

    §18.2 ruling 1: *"``guardian`` is an entity of the Students bounded
    context — its own aggregate, its own table, its own repository,
    inside the BC that already holds the guardian data."* §18.4 draws the
    boundary of what that entity is: *"the ruling admits **one** entity
    with a name and a phone, not a party model"* — ``persons``,
    ``parties``, ``party`` and ``PartyModel`` stay forbidden (§18.8).

    **Five fields, and §18.5's "and nothing else" applies to them.**
    Absent by ruling: **no ``email``** — R-9's *"no guardian machinery
    (email etc.)"* names it — and no ``address``, ``national_id``,
    ``occupation``, ``notes``, ``status`` or ``is_active``, for which
    there is no production evidence and no lifecycle in §4.

    **No financial surface at all** (§18.7 — OD-8 in terms): no
    ``payer_id``, ``is_payer``, ``payer_type``, ``billing_*``,
    ``account_*``, ``balance`` or ``discount_*``, not even nullable "for
    later". The legal-guardian / financial-payer distinction is E-14 and
    OD-8 holds it open; §18.7 discharges §16.2 blocker 1 only, so family
    billing remains NOT_DECIDED.

    **``full_name_ar`` is independent.** §18.5: parity with
    ``students.first_name_ar``/``last_name_ar``, and *"no transliteration
    and no auto-fill from ``full_name`` — P-07 forbids it"*. A missing
    Arabic name is an explicit NULL, never generated.

    **No lifecycle.** There is no ``deactivate``, no ``archive`` and no
    delete: §18.10 item 2 leaves guardian deletion undecided — *"No
    ``DELETE`` on ``guardians``, no cascade from ``students``, no orphan
    cleanup. An unlinked guardian row is retained."* Unlinking removes an
    association elsewhere; it never touches this aggregate.

    **No uniqueness, and none may be added.** §18.5: *"Two guardians may
    share a name and a phone. A uniqueness rule here would be an invented
    deduplication policy (§18.10 item 1)."* So this class holds no
    normalisation, no matching, no ``merge`` and no equality rule beyond
    identity — guardian *search* may legitimately return several rows and
    the operator picks one.

    **The two free-text student columns are not this aggregate's
    source.** ``students.guardian_name``/``guardian_phone`` are retained,
    unchanged, and never synchronised in either direction (§18.6) — not
    by a trigger, a mapper side effect or a backfill. Nothing here reads
    or writes them.

    ``version`` is the ConcurrencyToken (ADR-028 P4) — ``update`` is a
    real edit on a shared row, so the guard has work to do — and it is
    never exposed at the API boundary (§18.9).
    """

    tenant_id: str
    full_name: str
    full_name_ar: str | None = None
    phone: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def register(
        *,
        tenant_id: str,
        full_name: str,
        full_name_ar: str | None = None,
        phone: str | None = None,
        guardian_id: GuardianId | None = None,
    ) -> "Guardian":
        """``RegisterGuardian`` (§18.8 — released command name).

        Guards are the minimum the authorized column set implies: a
        guardian belongs to a tenant and has a name. ``full_name_ar`` and
        ``phone`` are nullable by ruling, so neither is required and
        neither is derived from the other fields.

        Nothing here probes for an existing guardian with the same name or
        phone. §18.10 item 1 withholds every rule that would make such a
        probe meaningful — *"no uniqueness rule on name or phone, no
        normalisation, no fuzzy match, no ``MergeGuardians`` command"* —
        so registering a second row for what may be the same person is
        permitted, and choosing to reuse an existing one instead is the
        operator's decision, made against the search read.
        """
        Guard.against_empty(tenant_id, "tenant_id")
        Guard.against_empty(full_name, "full_name")
        now = datetime.now(UTC)
        guardian = Guardian(
            id=guardian_id or GuardianId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            full_name=full_name,
            full_name_ar=full_name_ar,
            phone=phone,
            created_at=now,
            updated_at=now,
        )
        guardian.record_event(
            GuardianRegistered(
                aggregate_id=str(guardian.id),
                aggregate_type="Guardian",
                guardian_id=str(guardian.id),
                tenant_id=tenant_id,
                full_name=full_name,
                full_name_ar=full_name_ar,
                phone=phone,
            )
        )
        return guardian

    def update(
        self,
        *,
        full_name: str | None = None,
        full_name_ar: str | None = None,
        phone: str | None = None,
    ) -> None:
        """``UpdateGuardian`` (§18.8 — released command name).

        Field edits on the three editable columns, ``None`` meaning "not
        supplied" — the house partial-update idiom (``Student.update``).
        Editing ``full_name`` never touches ``full_name_ar`` and editing
        ``full_name_ar`` never touches ``full_name``: P-07 forbids
        deriving either from the other (§18.5).

        There is no status edge to update — the guardian has no
        lifecycle — and no link is affected: which students this guardian
        stands for is the link table's business, and correcting a
        relationship is an update on the link row, not on the person.
        """
        if full_name is not None:
            Guard.against_empty(full_name, "full_name")
            self.full_name = full_name
        if full_name_ar is not None:
            self.full_name_ar = full_name_ar
        if phone is not None:
            self.phone = phone
        self.updated_at = datetime.now(UTC)
        self._increment_version()
        self.record_event(
            GuardianUpdated(
                aggregate_id=str(self.id),
                aggregate_type="Guardian",
                guardian_id=str(self.id),
                tenant_id=self.tenant_id,
                full_name=self.full_name,
                full_name_ar=self.full_name_ar,
                phone=self.phone,
            )
        )
