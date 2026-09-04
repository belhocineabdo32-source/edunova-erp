"""ACT-26 (ADR-037 §18, Amendment A1) — guardian persistence tests.

Covers the two authorized tables of §18.5 at the repository layer:

* **both cardinalities** (§18.2 ruling 2) — two guardians for one student
  and one guardian for many students, each read from its own direction,
  which a ``parent_id`` column could not have expressed (§18.6)
* the **sibling derivation** (§18.6) — "the students sharing a
  ``guardian_id`` within the tenant", a read, never a stored row
* **tenant isolation** — unscoped writes refused (ADR-028 §9), cross-tenant
  reads empty, cross-tenant siblings invisible
* **the absence of any unique constraint on ``guardians``** (§18.5, §18.10
  item 1) — two rows with an identical name and phone insert successfully,
  because a uniqueness rule here would be an invented deduplication policy
* the presence of ``uq_student_guardian_pair`` — one link per pair, the
  relationship kind being an attribute of the pair and not part of its key
* version-guarded ``update`` and ``remove`` (ADR-028 P4) -> ``ConflictError``
* the unlink that removes an **association, never a person** (§18.10 item 2
  — the ``guardians`` row survives, and there is no ``remove`` on the
  guardian repository at all)
* the zero-translation mappers (§12) — ``school_id == tenant_id`` on every
  guardian write, ``relationship`` stored as the PG name-token verbatim
  (R-8), and no name or phone copied onto the link row
"""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.domains.shared.exceptions import ConflictError
from app.domains.student.entities.guardian import Guardian
from app.domains.student.entities.student_guardian import StudentGuardian
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship,
)
from app.infrastructure.persistence.student.guardian_repository import (
    SqlAlchemyGuardianRepository,
)
from app.infrastructure.persistence.student.student_guardian_repository import (
    SqlAlchemyStudentGuardianRepository,
)

TENANT = "school-1"
OTHER_TENANT = "school-2"


@pytest.fixture
def guardians(session):
    return SqlAlchemyGuardianRepository(session, tenant_id=TENANT)


@pytest.fixture
def links(session):
    return SqlAlchemyStudentGuardianRepository(session, tenant_id=TENANT)


@pytest.fixture
def add_guardian(session):
    """A guardian committed through its repository (the test owns commit —
    UoW parity)."""

    def _add(
        *,
        tenant_id: str = TENANT,
        full_name: str = "Mary Byron",
        full_name_ar: str | None = None,
        phone: str | None = "+213-555-0001",
    ) -> Guardian:
        repo = SqlAlchemyGuardianRepository(session, tenant_id=tenant_id)
        guardian = Guardian.register(
            tenant_id=tenant_id,
            full_name=full_name,
            full_name_ar=full_name_ar,
            phone=phone,
        )
        repo.add(guardian)
        session.commit()
        guardian.pull_events()
        return repo.get_by_id(guardian.id)

    return _add


@pytest.fixture
def add_link(session):
    def _add(
        *,
        tenant_id: str = TENANT,
        student_id: str,
        guardian_id: str,
        relationship: GuardianRelationship = GuardianRelationship.MOTHER,
        created_by: str | None = "user-1",
    ) -> StudentGuardian:
        repo = SqlAlchemyStudentGuardianRepository(
            session, tenant_id=tenant_id
        )
        link = StudentGuardian.link(
            tenant_id=tenant_id,
            student_id=student_id,
            guardian_id=guardian_id,
            relationship=relationship,
            created_by=created_by,
        )
        repo.add(link)
        session.commit()
        link.pull_events()
        return repo.get_by_id(link.id)

    return _add


class TestGuardianRoundtrip:
    def test_add_and_get_roundtrip(self, add_guardian) -> None:
        guardian = add_guardian(
            full_name="Mary Byron", full_name_ar="ماري", phone="0555000111"
        )
        assert guardian is not None
        assert guardian.full_name == "Mary Byron"
        assert guardian.full_name_ar == "ماري"
        assert guardian.phone == "0555000111"
        assert guardian.tenant_id == TENANT
        assert guardian.version == 1

    def test_optional_columns_stay_null(self, session, add_guardian) -> None:
        """``full_name_ar`` and ``phone`` are nullable by ruling and neither
        is derived from ``full_name`` (P-07)."""
        guardian = add_guardian(full_name="Solo", full_name_ar=None, phone=None)
        assert guardian.full_name_ar is None
        assert guardian.phone is None
        row = (
            session.execute(
                text(
                    "SELECT full_name_ar, phone FROM guardians WHERE id = :id"
                ),
                {"id": str(guardian.id)},
            )
            .mappings()
            .one()
        )
        assert row["full_name_ar"] is None
        assert row["phone"] is None

    def test_mapper_mirrors_school_id_onto_tenant(
        self, session, add_guardian
    ) -> None:
        guardian = add_guardian()
        row = (
            session.execute(
                text(
                    "SELECT school_id, tenant_id, version FROM guardians "
                    "WHERE id = :id"
                ),
                {"id": str(guardian.id)},
            )
            .mappings()
            .one()
        )
        # ADR-027 zero-translation mirror — school_id IS tenant_id.
        assert row["school_id"] == TENANT
        assert row["tenant_id"] == TENANT
        assert row["version"] == 1

    def test_list_by_tenant_isolates(self, session, add_guardian) -> None:
        add_guardian(full_name="Here")
        add_guardian(tenant_id=OTHER_TENANT, full_name="Elsewhere")
        repo = SqlAlchemyGuardianRepository(session, tenant_id=TENANT)
        assert {g.full_name for g in repo.list_by_tenant(TENANT)} == {"Here"}
        assert {g.full_name for g in repo.list_by_tenant(OTHER_TENANT)} == {
            "Elsewhere"
        }

    def test_scoped_get_never_leaks(self, session, add_guardian) -> None:
        guardian = add_guardian()
        repo_a = SqlAlchemyGuardianRepository(session, tenant_id=TENANT)
        repo_b = SqlAlchemyGuardianRepository(session, tenant_id=OTHER_TENANT)
        assert repo_a.get_by_id(guardian.id) is not None
        assert repo_b.get_by_id(guardian.id) is None
        assert repo_a.exists_by_id(guardian.id) is True
        assert repo_b.exists_by_id(guardian.id) is False


class TestNoUniquenessOnGuardians:
    """§18.5: *"Two guardians may share a name and a phone. A uniqueness
    rule here would be an invented deduplication policy (§18.10 item 1)."*
    ACT-26 field 15 names adding one as a risk, so this is a regression
    guard, not an incidental observation."""

    def test_identical_name_and_phone_insert_successfully(
        self, session, add_guardian
    ) -> None:
        first = add_guardian(full_name="Mary Byron", phone="0555000111")
        second = add_guardian(full_name="Mary Byron", phone="0555000111")
        assert first.id != second.id
        count = session.execute(
            text(
                "SELECT COUNT(*) FROM guardians WHERE full_name = 'Mary Byron'"
            )
        ).scalar()
        assert count == 2

    def test_identical_arabic_name_also_permitted(
        self, session, add_guardian
    ) -> None:
        add_guardian(full_name="A", full_name_ar="نفس", phone=None)
        add_guardian(full_name="B", full_name_ar="نفس", phone=None)
        count = session.execute(
            text("SELECT COUNT(*) FROM guardians WHERE full_name_ar = 'نفس'")
        ).scalar()
        assert count == 2

    def test_no_unique_constraint_or_index_on_guardians(self, engine) -> None:
        from sqlalchemy import inspect

        inspector = inspect(engine)
        assert inspector.get_unique_constraints("guardians") == []
        assert [
            ix for ix in inspector.get_indexes("guardians") if ix["unique"]
        ] == []


class TestGuardianSearch:
    def test_search_matches_all_three_columns(
        self, session, guardians, add_guardian
    ) -> None:
        add_guardian(full_name="Mary Byron", phone="0555000111")
        add_guardian(full_name="Anne Blunt", full_name_ar="آن", phone="0666")
        assert len(guardians.search(TENANT, "byron")) == 1
        assert len(guardians.search(TENANT, "آن")) == 1
        assert len(guardians.search(TENANT, "0666")) == 1

    def test_search_may_return_several_rows(
        self, guardians, add_guardian
    ) -> None:
        """§18.10 item 1 — the read "may legitimately return several rows";
        no ranking collapses them and the operator picks."""
        add_guardian(full_name="Mary Byron", phone="0555000111")
        add_guardian(full_name="Mary Byron", phone="0555000111")
        assert len(guardians.search(TENANT, "Mary Byron")) == 2

    def test_search_does_not_normalise_phone_numbers(
        self, guardians, add_guardian
    ) -> None:
        """A ``0555`` and a ``+213555`` are simply different strings — no
        normalisation, no fuzzy match (§18.10 item 1). The two rows below are
        the same real phone number in two notations, and this read does not
        know that: searching the local form finds only the local row."""
        add_guardian(full_name="Local", phone="0555000111")
        add_guardian(full_name="International", phone="+213555000111")
        local = guardians.search(TENANT, "0555000111")
        assert [g.full_name for g in local] == ["Local"]
        assert [g.full_name for g in guardians.search(TENANT, "+213")] == [
            "International"
        ]
        # The digits both notations share do match both — a plain contains,
        # nothing cleverer.
        assert len(guardians.search(TENANT, "555000111")) == 2

    def test_empty_term_returns_nothing(self, guardians, add_guardian) -> None:
        add_guardian()
        assert guardians.search(TENANT, "") == []
        assert guardians.search(TENANT, "   ") == []

    def test_search_is_tenant_scoped(self, guardians, add_guardian) -> None:
        add_guardian(tenant_id=OTHER_TENANT, full_name="Mary Byron")
        assert guardians.search(TENANT, "Mary") == []
        assert len(guardians.search(OTHER_TENANT, "Mary")) == 1

    def test_search_honours_the_limit(self, guardians, add_guardian) -> None:
        for _ in range(4):
            add_guardian(full_name="Mary Byron")
        assert len(guardians.search(TENANT, "Mary", limit=2)) == 2


class TestBothCardinalities:
    """§18.2 ruling 2 — "Student N..M Guardian, both directions
    representable"."""

    def test_two_guardians_for_one_student(
        self, links, seed, add_guardian, add_link
    ) -> None:
        student = seed()
        father = add_guardian(full_name="George Byron")
        mother = add_guardian(full_name="Anne Milbanke")
        add_link(
            student_id=str(student.id),
            guardian_id=str(father.id),
            relationship=GuardianRelationship.FATHER,
        )
        add_link(
            student_id=str(student.id),
            guardian_id=str(mother.id),
            relationship=GuardianRelationship.MOTHER,
        )
        found = links.list_by_student(TENANT, str(student.id))
        assert len(found) == 2
        assert {str(link.guardian_id) for link in found} == {
            str(father.id),
            str(mother.id),
        }
        assert {link.relationship for link in found} == {
            GuardianRelationship.FATHER,
            GuardianRelationship.MOTHER,
        }

    def test_one_guardian_for_many_students(
        self, links, seed, add_guardian, add_link
    ) -> None:
        first = seed(student_code="STU-0001")
        second = seed(student_code="STU-0002")
        guardian = add_guardian(full_name="Anne Milbanke")
        add_link(student_id=str(first.id), guardian_id=str(guardian.id))
        add_link(student_id=str(second.id), guardian_id=str(guardian.id))
        found = links.list_by_guardian(TENANT, str(guardian.id))
        assert len(found) == 2
        assert {link.student_id for link in found} == {
            str(first.id),
            str(second.id),
        }

    def test_a_student_may_have_no_guardian(self, links, seed) -> None:
        """§18.2 ruling 3 — the link is optional; nothing makes one
        mandatory (§18.10 item 3)."""
        student = seed()
        assert links.list_by_student(TENANT, str(student.id)) == []

    def test_link_row_copies_no_attribute_of_either_side(
        self, session, seed, add_guardian, add_link
    ) -> None:
        """Reference identity only — no name or phone denormalised onto the
        link row."""
        student = seed()
        guardian = add_guardian(full_name="Anne Milbanke", phone="0555")
        link = add_link(
            student_id=str(student.id), guardian_id=str(guardian.id)
        )
        row = (
            session.execute(
                text("SELECT * FROM student_guardians WHERE id = :id"),
                {"id": str(link.id)},
            )
            .mappings()
            .one()
        )
        assert set(row.keys()) == {
            "id",
            "tenant_id",
            "student_id",
            "guardian_id",
            "relationship",
            "version",
            "created_at",
            "updated_at",
            "created_by",
        }
        # R-8 — the PG enum stores the member name verbatim.
        assert row["relationship"] == "MOTHER"
        assert row["created_by"] == "user-1"
        assert row["version"] == 1


class TestOneLinkPerPair:
    def test_duplicate_pair_violates_the_unique_constraint(
        self, session, seed, add_guardian, add_link
    ) -> None:
        student = seed()
        guardian = add_guardian()
        add_link(student_id=str(student.id), guardian_id=str(guardian.id))
        repo = SqlAlchemyStudentGuardianRepository(session, tenant_id=TENANT)
        duplicate = StudentGuardian.link(
            tenant_id=TENANT,
            student_id=str(student.id),
            guardian_id=str(guardian.id),
            relationship=GuardianRelationship.FATHER,
        )
        with pytest.raises(IntegrityError):
            repo.add(duplicate)
            session.commit()

    def test_the_named_pair_constraint_exists(self, engine) -> None:
        from sqlalchemy import inspect

        names = {
            uc["name"]
            for uc in inspect(engine).get_unique_constraints(
                "student_guardians"
            )
        }
        assert "uq_student_guardian_pair" in names

    def test_same_pair_in_another_tenant_is_a_different_pair(
        self, session, seed, add_guardian, add_link
    ) -> None:
        student = seed()
        guardian = add_guardian()
        add_link(student_id=str(student.id), guardian_id=str(guardian.id))
        add_link(
            tenant_id=OTHER_TENANT,
            student_id=str(student.id),
            guardian_id=str(guardian.id),
        )
        session.commit()
        count = session.execute(
            text("SELECT COUNT(*) FROM student_guardians")
        ).scalar()
        assert count == 2

    def test_find_by_pair(self, links, seed, add_guardian, add_link) -> None:
        student = seed()
        guardian = add_guardian()
        add_link(student_id=str(student.id), guardian_id=str(guardian.id))
        assert (
            links.find_by_pair(TENANT, str(student.id), str(guardian.id))
            is not None
        )
        assert (
            links.find_by_pair(TENANT, str(student.id), "no-such-guardian")
            is None
        )
        assert (
            links.find_by_pair(
                OTHER_TENANT, str(student.id), str(guardian.id)
            )
            is None
        )


class TestSiblingDerivation:
    """§18.6 — "the students sharing a ``guardian_id`` within the tenant".
    A read over the link table; no ``Sibling`` entity, no ``siblings``
    table, no ``family_id``, no stored or cached count."""

    def test_students_sharing_a_guardian_are_siblings(
        self, links, seed, add_guardian, add_link
    ) -> None:
        ada = seed(student_code="STU-0001")
        allegra = seed(student_code="STU-0002")
        guardian = add_guardian(full_name="George Byron")
        add_link(student_id=str(ada.id), guardian_id=str(guardian.id))
        add_link(student_id=str(allegra.id), guardian_id=str(guardian.id))
        assert links.list_sibling_student_ids(TENANT, str(ada.id)) == [
            str(allegra.id)
        ]
        assert links.list_sibling_student_ids(TENANT, str(allegra.id)) == [
            str(ada.id)
        ]

    def test_the_subject_is_never_its_own_sibling(
        self, links, seed, add_guardian, add_link
    ) -> None:
        ada = seed()
        guardian = add_guardian()
        add_link(student_id=str(ada.id), guardian_id=str(guardian.id))
        assert links.list_sibling_student_ids(TENANT, str(ada.id)) == []

    def test_two_shared_guardians_yield_one_distinct_sibling(
        self, links, seed, add_guardian, add_link
    ) -> None:
        ada = seed(student_code="STU-0001")
        allegra = seed(student_code="STU-0002")
        father = add_guardian(full_name="George Byron")
        mother = add_guardian(full_name="Anne Milbanke")
        for student in (ada, allegra):
            add_link(
                student_id=str(student.id),
                guardian_id=str(father.id),
                relationship=GuardianRelationship.FATHER,
            )
            add_link(
                student_id=str(student.id),
                guardian_id=str(mother.id),
                relationship=GuardianRelationship.MOTHER,
            )
        assert links.list_sibling_student_ids(TENANT, str(ada.id)) == [
            str(allegra.id)
        ]

    def test_half_siblings_sharing_one_guardian_appear(
        self, links, seed, add_guardian, add_link
    ) -> None:
        """Sharing *either* guardian is enough — and no rule here
        distinguishes a half-sibling, because no source provides one."""
        ada = seed(student_code="STU-0001")
        other = seed(student_code="STU-0002")
        shared = add_guardian(full_name="George Byron")
        only_ada = add_guardian(full_name="Anne Milbanke")
        add_link(student_id=str(ada.id), guardian_id=str(shared.id))
        add_link(student_id=str(other.id), guardian_id=str(shared.id))
        add_link(student_id=str(ada.id), guardian_id=str(only_ada.id))
        assert links.list_sibling_student_ids(TENANT, str(ada.id)) == [
            str(other.id)
        ]

    def test_unrelated_students_are_not_siblings(
        self, links, seed, add_guardian, add_link
    ) -> None:
        ada = seed(student_code="STU-0001")
        stranger = seed(student_code="STU-0002")
        add_link(
            student_id=str(ada.id),
            guardian_id=str(add_guardian(full_name="A").id),
        )
        add_link(
            student_id=str(stranger.id),
            guardian_id=str(add_guardian(full_name="B").id),
        )
        assert links.list_sibling_student_ids(TENANT, str(ada.id)) == []

    def test_a_student_with_no_link_has_no_siblings(
        self, links, seed
    ) -> None:
        assert links.list_sibling_student_ids(TENANT, str(seed().id)) == []

    def test_siblings_do_not_cross_tenants(
        self, links, seed, add_guardian, add_link
    ) -> None:
        ada = seed(student_code="STU-0001")
        elsewhere = seed(tenant_id=OTHER_TENANT, student_code="STU-0002")
        guardian = add_guardian()
        add_link(student_id=str(ada.id), guardian_id=str(guardian.id))
        add_link(
            tenant_id=OTHER_TENANT,
            student_id=str(elsewhere.id),
            guardian_id=str(guardian.id),
        )
        assert links.list_sibling_student_ids(TENANT, str(ada.id)) == []

    def test_the_derivation_stores_nothing(
        self, session, links, seed, add_guardian, add_link
    ) -> None:
        ada = seed(student_code="STU-0001")
        allegra = seed(student_code="STU-0002")
        guardian = add_guardian()
        add_link(student_id=str(ada.id), guardian_id=str(guardian.id))
        add_link(student_id=str(allegra.id), guardian_id=str(guardian.id))
        before = session.execute(
            text("SELECT COUNT(*) FROM student_guardians")
        ).scalar()
        links.list_sibling_student_ids(TENANT, str(ada.id))
        links.list_sibling_student_ids(TENANT, str(allegra.id))
        after = session.execute(
            text("SELECT COUNT(*) FROM student_guardians")
        ).scalar()
        assert before == after == 2


class TestTenantIsolation:
    def test_guardian_add_requires_a_tenant(self, session) -> None:
        repo = SqlAlchemyGuardianRepository(session)
        with pytest.raises(ValueError):
            repo.add(Guardian.register(tenant_id=TENANT, full_name="Mary"))

    def test_guardian_update_requires_a_tenant(
        self, session, add_guardian
    ) -> None:
        guardian = add_guardian()
        with pytest.raises(ValueError):
            SqlAlchemyGuardianRepository(session).update(guardian)

    def test_link_add_requires_a_tenant(self, session, seed) -> None:
        repo = SqlAlchemyStudentGuardianRepository(session)
        with pytest.raises(ValueError):
            repo.add(
                StudentGuardian.link(
                    tenant_id=TENANT,
                    student_id=str(seed().id),
                    guardian_id="g-1",
                    relationship=GuardianRelationship.OTHER,
                )
            )

    def test_link_update_and_remove_require_a_tenant(
        self, session, seed, add_guardian, add_link
    ) -> None:
        link = add_link(
            student_id=str(seed().id), guardian_id=str(add_guardian().id)
        )
        unscoped = SqlAlchemyStudentGuardianRepository(session)
        with pytest.raises(ValueError):
            unscoped.update(link)
        with pytest.raises(ValueError):
            unscoped.remove(link)

    def test_cross_tenant_link_reads_are_empty(
        self, session, seed, add_guardian, add_link
    ) -> None:
        student = seed()
        guardian = add_guardian()
        link = add_link(
            student_id=str(student.id), guardian_id=str(guardian.id)
        )
        other = SqlAlchemyStudentGuardianRepository(
            session, tenant_id=OTHER_TENANT
        )
        assert other.get_by_id(link.id) is None
        assert other.exists_by_id(link.id) is False
        assert other.list_by_student(OTHER_TENANT, str(student.id)) == []
        assert other.list_by_guardian(OTHER_TENANT, str(guardian.id)) == []


class TestOptimisticLocking:
    def test_stale_guardian_update_raises_conflict(
        self, session, guardians, add_guardian
    ) -> None:
        guardian = add_guardian()
        session.execute(
            text("UPDATE guardians SET version = 99 WHERE id = :id"),
            {"id": str(guardian.id)},
        )
        session.commit()
        guardian.update(full_name="Mary Somerville")
        with pytest.raises(ConflictError):
            guardians.update(guardian)

    def test_successful_guardian_update_advances_base_version(
        self, session, guardians, add_guardian
    ) -> None:
        guardian = add_guardian()
        guardian.update(full_name="Mary Somerville")
        guardians.update(guardian)
        session.commit()
        reloaded = guardians.get_by_id(guardian.id)
        assert reloaded.full_name == "Mary Somerville"
        assert reloaded.version == 2
        reloaded.update(phone="0777")
        guardians.update(reloaded)
        session.commit()
        final = guardians.get_by_id(guardian.id)
        assert final.phone == "0777"
        assert final.version == 3

    def test_cross_tenant_guardian_update_is_a_conflict(
        self, session, add_guardian
    ) -> None:
        guardian = add_guardian()
        guardian.update(full_name="Hijacked")
        other = SqlAlchemyGuardianRepository(session, tenant_id=OTHER_TENANT)
        with pytest.raises(ConflictError):
            other.update(guardian)

    def test_relationship_correction_bumps_the_row_in_place(
        self, session, links, seed, add_guardian, add_link
    ) -> None:
        """§18.5 — the correction is an UPDATE on the existing row, never a
        second row."""
        student = seed()
        guardian = add_guardian()
        link = add_link(
            student_id=str(student.id),
            guardian_id=str(guardian.id),
            relationship=GuardianRelationship.MOTHER,
        )
        link.change_relationship(GuardianRelationship.OTHER)
        links.update(link)
        session.commit()
        reloaded = links.get_by_id(link.id)
        assert reloaded.relationship is GuardianRelationship.OTHER
        assert reloaded.version == 2
        count = session.execute(
            text("SELECT COUNT(*) FROM student_guardians")
        ).scalar()
        assert count == 1

    def test_stale_link_update_raises_conflict(
        self, session, links, seed, add_guardian, add_link
    ) -> None:
        link = add_link(
            student_id=str(seed().id), guardian_id=str(add_guardian().id)
        )
        session.execute(
            text("UPDATE student_guardians SET version = 99 WHERE id = :id"),
            {"id": str(link.id)},
        )
        session.commit()
        link.change_relationship(GuardianRelationship.FATHER)
        with pytest.raises(ConflictError):
            links.update(link)


class TestUnlinkRemovesAnAssociationNeverAPerson:
    def test_remove_deletes_the_link_row_only(
        self, session, links, guardians, seed, add_guardian, add_link
    ) -> None:
        student = seed()
        guardian = add_guardian()
        link = add_link(
            student_id=str(student.id), guardian_id=str(guardian.id)
        )
        link.unlink()
        links.remove(link)
        session.commit()
        assert links.get_by_id(link.id) is None
        # §18.10 item 2 — the guardian row is retained; so is the student.
        assert guardians.get_by_id(guardian.id) is not None
        assert (
            session.execute(
                text("SELECT COUNT(*) FROM students WHERE id = :id"),
                {"id": str(student.id)},
            ).scalar()
            == 1
        )

    def test_removing_one_link_leaves_the_other(
        self, links, seed, add_guardian, add_link
    ) -> None:
        student = seed()
        father = add_guardian(full_name="George Byron")
        mother = add_guardian(full_name="Anne Milbanke")
        first = add_link(
            student_id=str(student.id),
            guardian_id=str(father.id),
            relationship=GuardianRelationship.FATHER,
        )
        add_link(
            student_id=str(student.id),
            guardian_id=str(mother.id),
            relationship=GuardianRelationship.MOTHER,
        )
        links.remove(first)
        remaining = links.list_by_student(TENANT, str(student.id))
        assert [str(link.guardian_id) for link in remaining] == [
            str(mother.id)
        ]

    def test_stale_remove_raises_conflict(
        self, session, links, seed, add_guardian, add_link
    ) -> None:
        """A concurrent correction and an unlink racing on one pair must not
        both believe they won (P4)."""
        link = add_link(
            student_id=str(seed().id), guardian_id=str(add_guardian().id)
        )
        session.execute(
            text("UPDATE student_guardians SET version = 99 WHERE id = :id"),
            {"id": str(link.id)},
        )
        session.commit()
        with pytest.raises(ConflictError):
            links.remove(link)

    def test_cross_tenant_remove_is_a_conflict(
        self, session, seed, add_guardian, add_link
    ) -> None:
        link = add_link(
            student_id=str(seed().id), guardian_id=str(add_guardian().id)
        )
        other = SqlAlchemyStudentGuardianRepository(
            session, tenant_id=OTHER_TENANT
        )
        with pytest.raises(ConflictError):
            other.remove(link)

    def test_the_guardian_repository_offers_no_remove(self) -> None:
        """§18.10 item 2 — no ``DELETE`` on ``guardians``, no cascade from
        ``students``, no orphan cleanup."""
        assert not hasattr(SqlAlchemyGuardianRepository, "remove")
        assert not hasattr(SqlAlchemyGuardianRepository, "delete")
        assert not hasattr(SqlAlchemyGuardianRepository, "merge")

    def test_an_unlinked_guardian_row_is_retained_and_searchable(
        self, links, guardians, seed, add_guardian, add_link
    ) -> None:
        guardian = add_guardian(full_name="Retained Person")
        link = add_link(
            student_id=str(seed().id), guardian_id=str(guardian.id)
        )
        links.remove(link)
        assert links.list_by_guardian(TENANT, str(guardian.id)) == []
        assert len(guardians.search(TENANT, "Retained")) == 1
