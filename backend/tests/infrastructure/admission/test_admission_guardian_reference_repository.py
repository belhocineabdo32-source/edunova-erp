"""ACT-27 — persistence of the admission guardian reference (ADR-037 §18.6,
migration ``b8c9d0e1f2a3``).

The reference is *one nullable identity-only column* on
``admission_requests``. These tests are about the four things persistence
alone can prove:

1. **Zero translation** (ADR-027) — ``guardian_id`` is stored as itself and
   restored as itself, and absent means SQL NULL rather than a defaulted or
   invented value.
2. **No synchronisation in either direction** (§18.6) — writing the
   reference never fills ``guardian_name``/``guardian_phone``, and writing
   the free-text pair never invents a ``guardian_id``. The two
   representations coexist in the same row, untouched by each other. This
   is the mapper-side-effect ban stated as an executable check.
3. **Operator-selected reuse** (field 11) — a second child referencing the
   guardian the operator chose inserts **no second ``guardians`` row**. The
   proof is a row count, not a dedup assertion: nothing here matched,
   normalised or merged anything.
4. **Admission writes no guardian** (§18.6) — the admission repository is a
   reader of the Students BC. Adding, updating and removing admission
   requests leaves ``guardians`` byte-identical.

Historical rows are covered too: a request written before ``guardians``
existed carries free text and a NULL reference, and stays fully readable —
field 12's "no historical value is destroyed", and §18.10 item 8's refusal
to backfill, are the same fact seen from two sides.

Tenant isolation (P3) is asserted on the reference-carrying read paths.
"""

from __future__ import annotations

import pytest
from sqlalchemy import func, select, text

from app.domains.admission.entities.admission_request import AdmissionRequest
from app.domains.admission.value_objects import Applicant
from app.domains.admission.value_objects.guardian_data import GuardianData
from app.domains.student.entities.guardian import Guardian
from app.domains.student.identifiers import GuardianId
from app.infrastructure.persistence.admission.admission_request_repository import (
    SqlAlchemyAdmissionRequestRepository,
)
from app.infrastructure.persistence.student.guardian_repository import (
    SqlAlchemyGuardianRepository,
)
from app.infrastructure.persistence.student.guardian_tables import (
    guardians_table,
)

GUARDIAN_ID = "guardian-0001"
OTHER_GUARDIAN_ID = "guardian-0002"


@pytest.fixture
def guardians(engine):
    """``guardians`` alongside the admission tables on the same in-memory DB.

    The FK itself is PG-only (the migration guards it with
    ``_is_postgresql()`` and the core table mirrors shapes only), so sqlite
    holds the column without the constraint. That is exactly the shape these
    tests need: they assert what the mapper and the repositories do, not what
    the database refuses.
    """
    guardians_table.create(engine)
    yield guardians_table
    guardians_table.drop(engine)


def _applicant(**kw) -> Applicant:
    defaults = {"first_name": "Ada", "last_name": "Lovelace"}
    defaults.update(kw)
    return Applicant(**defaults)


def _request(**kw) -> AdmissionRequest:
    defaults = {
        "tenant_id": "school-1",
        "applicant": _applicant(),
        "program_id": "prog-1",
        "level_id": "lvl-1",
    }
    defaults.update(kw)
    return AdmissionRequest.create(**defaults)


def _seed_guardian(
    session,
    *,
    guardian_id: str = GUARDIAN_ID,
    tenant: str = "school-1",
    full_name: str = "Karim Benali",
    full_name_ar: str | None = "كريم بن علي",
    phone: str | None = "0555111222",
) -> Guardian:
    guardian = Guardian.register(
        tenant_id=tenant,
        full_name=full_name,
        full_name_ar=full_name_ar,
        phone=phone,
        guardian_id=GuardianId(guardian_id),
    )
    SqlAlchemyGuardianRepository(session, tenant_id=tenant).add(guardian)
    session.commit()
    return guardian


def _row(session, request_id: str):
    return session.execute(
        text(
            "SELECT guardian_id, guardian_name, guardian_phone "
            "FROM admission_requests WHERE id = :id"
        ),
        {"id": request_id},
    ).first()


def _guardian_count(session) -> int:
    return session.execute(
        select(func.count()).select_from(guardians_table)
    ).scalar_one()


class TestGuardianReferenceRoundTrip:
    """ADR-027 zero translation — the id is stored as itself."""

    def test_the_reference_round_trips_verbatim(
        self, session, request_repo, guardians,
    ) -> None:
        _seed_guardian(session)
        r = _request(guardian_id=GUARDIAN_ID)
        request_repo.add(r)
        session.commit()

        loaded = request_repo.get_by_id(r.id)
        assert loaded is not None
        assert loaded.guardian_id == GUARDIAN_ID
        assert _row(session, str(r.id)).guardian_id == GUARDIAN_ID

    def test_a_request_without_a_reference_stores_null(
        self, session, request_repo,
    ) -> None:
        """Nullable by ruling: "making the reference NOT NULL ... would move
        ownership into Admission" (field 15). Absent is NULL, never ''."""
        r = _request()
        request_repo.add(r)
        session.commit()

        assert request_repo.get_by_id(r.id).guardian_id is None
        assert _row(session, str(r.id)).guardian_id is None

    def test_the_stored_value_is_a_plain_string_id(
        self, session, request_repo, guardians,
    ) -> None:
        """An id and nothing more — no serialised guardian, no JSON blob, no
        composed name. R-4 forbids Admission carrying guardian data."""
        _seed_guardian(session)
        r = _request(guardian_id=GUARDIAN_ID)
        request_repo.add(r)
        session.commit()

        stored = _row(session, str(r.id)).guardian_id
        assert isinstance(stored, str)
        assert stored == GUARDIAN_ID
        assert "Karim" not in stored
        assert "0555111222" not in stored

    def test_the_reference_survives_an_aggregate_update(
        self, session, request_repo, guardians,
    ) -> None:
        """The version-guarded UPDATE writes the whole row, so a status change
        must not silently drop the reference."""
        _seed_guardian(session)
        r = _request(guardian_id=GUARDIAN_ID)
        request_repo.add(r)
        session.commit()

        loaded = request_repo.get_by_id(r.id)
        loaded.cancel()
        request_repo.update(loaded)
        session.commit()

        reloaded = request_repo.get_by_id(r.id)
        assert reloaded.guardian_id == GUARDIAN_ID
        assert reloaded.version == 2

    def test_it_appears_in_list_by_tenant(
        self, session, request_repo, guardians,
    ) -> None:
        _seed_guardian(session)
        request_repo.add(_request(guardian_id=GUARDIAN_ID))
        request_repo.add(_request(applicant=_applicant(first_name="Nour")))
        session.commit()

        refs = {r.guardian_id for r in request_repo.list_by_tenant("school-1")}
        assert refs == {GUARDIAN_ID, None}


class TestNoSynchronisationInEitherDirection:
    """§18.6 — "no code may synchronise the two in either direction —
    neither a trigger, nor a mapper side effect, nor a backfill"."""

    def test_referencing_a_guardian_leaves_the_free_text_null(
        self, session, request_repo, guardians,
    ) -> None:
        """The forbidden direction A: the mapper does NOT fill
        ``guardian_name``/``guardian_phone`` from the referenced row."""
        _seed_guardian(session)
        r = _request(guardian_id=GUARDIAN_ID)
        request_repo.add(r)
        session.commit()

        row = _row(session, str(r.id))
        assert row.guardian_id == GUARDIAN_ID
        assert row.guardian_name is None
        assert row.guardian_phone is None
        assert request_repo.get_by_id(r.id).guardian is None

    def test_typing_free_text_invents_no_reference(
        self, session, request_repo,
    ) -> None:
        """The forbidden direction B: capture-only text creates no guardian
        and no id. §18.10 item 9 leaves registration-from-admission
        undecided, so there is nothing to point at."""
        r = _request(
            guardian=GuardianData(
                guardian_name="Karim Benali", guardian_phone="0555111222"
            )
        )
        request_repo.add(r)
        session.commit()

        row = _row(session, str(r.id))
        assert row.guardian_name == "Karim Benali"
        assert row.guardian_phone == "0555111222"
        assert row.guardian_id is None

    def test_both_representations_coexist_untouched(
        self, session, request_repo, guardians,
    ) -> None:
        """Field 9 — the free-text columns are "left untouched". A row may
        carry a reference AND older typed text, and neither overwrites the
        other, even when they disagree."""
        _seed_guardian(session)
        r = _request(
            guardian=GuardianData(
                guardian_name="Typed Differently", guardian_phone="0999000111"
            ),
            guardian_id=GUARDIAN_ID,
        )
        request_repo.add(r)
        session.commit()

        row = _row(session, str(r.id))
        assert row.guardian_id == GUARDIAN_ID
        assert row.guardian_name == "Typed Differently"
        assert row.guardian_phone == "0999000111"

        loaded = request_repo.get_by_id(r.id)
        assert loaded.guardian_id == GUARDIAN_ID
        assert loaded.guardian.guardian_name == "Typed Differently"

    def test_updating_the_guardian_row_does_not_touch_the_request(
        self, session, request_repo, guardians,
    ) -> None:
        """Editing the person in the Students BC changes no admission row —
        the request holds an id, so there is nothing cached to go stale."""
        _seed_guardian(session)
        r = _request(guardian_id=GUARDIAN_ID)
        request_repo.add(r)
        session.commit()
        before = _row(session, str(r.id))

        guardian_repo = SqlAlchemyGuardianRepository(session, tenant_id="school-1")
        guardian = guardian_repo.get_by_id(GuardianId(GUARDIAN_ID))
        guardian.update(full_name="Karim Benali Senior", phone="0555999888")
        guardian_repo.update(guardian)
        session.commit()

        after = _row(session, str(r.id))
        assert (after.guardian_id, after.guardian_name, after.guardian_phone) == (
            before.guardian_id,
            before.guardian_name,
            before.guardian_phone,
        )
        assert request_repo.get_by_id(r.id).version == 1


class TestHistoricalRowsRemainReadable:
    """Field 12 — "no historical value is destroyed"; §18.10 item 8 — no
    backfill of the reference from the free-text columns."""

    def test_a_legacy_free_text_row_loads_with_a_null_reference(
        self, session, request_repo,
    ) -> None:
        """Simulates a pre-ACT-27 row: the migration added the column
        nullable precisely because every existing request predates
        ``guardians``."""
        r = _request(
            guardian=GuardianData(
                guardian_name="Legacy Parent", guardian_phone="0770000000"
            )
        )
        request_repo.add(r)
        session.commit()
        session.execute(
            text("UPDATE admission_requests SET guardian_id = NULL WHERE id = :id"),
            {"id": str(r.id)},
        )
        session.commit()

        loaded = request_repo.get_by_id(r.id)
        assert loaded is not None
        assert loaded.guardian_id is None
        assert loaded.guardian.guardian_name == "Legacy Parent"
        assert loaded.guardian.guardian_phone == "0770000000"

    def test_a_legacy_row_survives_a_status_transition(
        self, session, request_repo,
    ) -> None:
        """Working a historical request through the pipeline neither
        destroys its text nor fabricates a reference for it."""
        r = _request(
            guardian=GuardianData(
                guardian_name="Legacy Parent", guardian_phone="0770000000"
            )
        )
        request_repo.add(r)
        session.commit()

        loaded = request_repo.get_by_id(r.id)
        loaded.cancel()
        request_repo.update(loaded)
        session.commit()

        row = _row(session, str(r.id))
        assert row.guardian_name == "Legacy Parent"
        assert row.guardian_phone == "0770000000"
        assert row.guardian_id is None

    def test_no_backfill_runs_on_read_or_write(
        self, session, request_repo, guardians,
    ) -> None:
        """Even with a guardian in the tenant whose name and phone match the
        free text exactly, nothing links them. A backfill "contains a
        deduplication rule" (§18.10 item 8) and none exists."""
        _seed_guardian(session, full_name="Karim Benali", phone="0555111222")
        r = _request(
            guardian=GuardianData(
                guardian_name="Karim Benali", guardian_phone="0555111222"
            )
        )
        request_repo.add(r)
        session.commit()

        request_repo.get_by_id(r.id)
        loaded = request_repo.get_by_id(r.id)
        loaded.cancel()
        request_repo.update(loaded)
        session.commit()

        assert _row(session, str(r.id)).guardian_id is None


class TestOperatorSelectedReuse:
    """Field 11 — "linking a second child to a guardian the operator chose
    creates no second ``guardians`` row", NOT that the system deduplicated."""

    def test_a_second_child_reuses_the_selected_guardian(
        self, session, request_repo, guardians,
    ) -> None:
        _seed_guardian(session)
        first = _request(applicant=_applicant(first_name="Ada"),
                         guardian_id=GUARDIAN_ID)
        request_repo.add(first)
        session.commit()
        second = _request(applicant=_applicant(first_name="Nour"),
                          guardian_id=GUARDIAN_ID)
        request_repo.add(second)
        session.commit()

        assert _guardian_count(session) == 1
        assert (
            request_repo.get_by_id(first.id).guardian_id
            == request_repo.get_by_id(second.id).guardian_id
            == GUARDIAN_ID
        )

    def test_the_reference_is_not_unique_across_requests(
        self, session, request_repo, guardians,
    ) -> None:
        """No unique constraint on ``admission_requests.guardian_id``: a
        family with three children is three requests on one guardian."""
        _seed_guardian(session)
        for name in ("Ada", "Nour", "Yacine"):
            request_repo.add(
                _request(applicant=_applicant(first_name=name),
                         guardian_id=GUARDIAN_ID)
            )
        session.commit()

        rows = request_repo.list_by_tenant("school-1")
        assert len(rows) == 3
        assert {r.guardian_id for r in rows} == {GUARDIAN_ID}
        assert _guardian_count(session) == 1

    def test_two_guardians_sharing_a_name_and_phone_stay_distinct(
        self, session, request_repo, guardians,
    ) -> None:
        """§18.5 — "two guardians may share a name and a phone". The operator
        picked one of them; persistence honours the pick and collapses
        nothing."""
        _seed_guardian(session, guardian_id=GUARDIAN_ID)
        _seed_guardian(session, guardian_id=OTHER_GUARDIAN_ID)
        assert _guardian_count(session) == 2

        request_repo.add(_request(guardian_id=OTHER_GUARDIAN_ID))
        session.commit()
        rows = request_repo.list_by_tenant("school-1")
        assert [r.guardian_id for r in rows] == [OTHER_GUARDIAN_ID]


class TestAdmissionNeverWritesAGuardian:
    """§18.6 — Admission is the consumer, never the owner: "no admission
    route may write, update or delete a ``guardians`` row"."""

    def test_adding_a_request_inserts_no_guardian(
        self, session, request_repo, guardians,
    ) -> None:
        before = _guardian_count(session)
        request_repo.add(_request(guardian_id="does-not-exist-here"))
        session.commit()
        assert _guardian_count(session) == before

    def test_updating_a_request_does_not_touch_guardians(
        self, session, request_repo, guardians,
    ) -> None:
        guardian = _seed_guardian(session)
        r = _request(guardian_id=GUARDIAN_ID)
        request_repo.add(r)
        session.commit()
        snapshot = session.execute(
            select(guardians_table).where(guardians_table.c.id == GUARDIAN_ID)
        ).mappings().one()

        loaded = request_repo.get_by_id(r.id)
        loaded.cancel()
        request_repo.update(loaded)
        session.commit()

        after = session.execute(
            select(guardians_table).where(guardians_table.c.id == GUARDIAN_ID)
        ).mappings().one()
        assert dict(after) == dict(snapshot)
        assert after["version"] == guardian.version

    def test_removing_a_request_leaves_the_guardian_standing(
        self, session, request_repo, guardians,
    ) -> None:
        """§18.10 item 2 — no cascade, no orphan cleanup. Deleting the
        request that referenced a guardian never deletes the person."""
        _seed_guardian(session)
        r = _request(guardian_id=GUARDIAN_ID)
        request_repo.add(r)
        session.commit()

        request_repo.remove(r)
        session.commit()

        assert request_repo.get_by_id(r.id) is None
        assert _guardian_count(session) == 1

    def test_the_admission_repository_module_names_no_guardian_write(
        self,
    ) -> None:
        """A source guard for the same rule: the admission persistence layer
        must not import the guardians table or its repository at all — the
        reference is an opaque string on this side of the boundary."""
        import inspect

        from app.infrastructure.persistence.admission import (
            admission_request_mapper,
            admission_request_repository,
        )

        for module in (admission_request_mapper, admission_request_repository):
            source = inspect.getsource(module)
            assert "guardians_table" not in source, module.__name__
            assert "GuardianRepository" not in source, module.__name__
            assert "Guardian(" not in source, module.__name__


class TestTenantIsolation:
    """P3 — the reference-carrying read paths are tenant-scoped like every
    other read."""

    def test_a_referencing_request_is_invisible_cross_tenant(
        self, session, request_repo, guardians,
    ) -> None:
        _seed_guardian(session)
        r = _request(guardian_id=GUARDIAN_ID)
        request_repo.add(r)
        session.commit()

        other = SqlAlchemyAdmissionRequestRepository(session, tenant_id="school-2")
        assert other.get_by_id(r.id) is None
        assert other.list_by_tenant("school-2") == []

    def test_each_tenant_sees_only_its_own_references(
        self, session, request_repo, guardians,
    ) -> None:
        _seed_guardian(session, guardian_id=GUARDIAN_ID, tenant="school-1")
        _seed_guardian(
            session, guardian_id=OTHER_GUARDIAN_ID, tenant="school-2"
        )
        mine = _request(guardian_id=GUARDIAN_ID)
        theirs = _request(tenant_id="school-2", guardian_id=OTHER_GUARDIAN_ID)
        request_repo.add(mine)
        SqlAlchemyAdmissionRequestRepository(session, tenant_id="school-2").add(
            theirs
        )
        session.commit()

        assert [r.guardian_id for r in request_repo.list_by_tenant("school-1")] == [
            GUARDIAN_ID
        ]
        other = SqlAlchemyAdmissionRequestRepository(session, tenant_id="school-2")
        assert [r.guardian_id for r in other.list_by_tenant("school-2")] == [
            OTHER_GUARDIAN_ID
        ]

    def test_an_unscoped_write_is_still_refused(self, session) -> None:
        """The new column changes nothing about ADR-028 P3."""
        unscoped = SqlAlchemyAdmissionRequestRepository(session)
        with pytest.raises(ValueError):
            unscoped.add(_request(guardian_id=GUARDIAN_ID))
