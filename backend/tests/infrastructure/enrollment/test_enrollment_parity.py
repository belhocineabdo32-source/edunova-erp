"""BCMP-002 — persistence parity tests (ADR-029 §7.4 / §9).

Proves the strangler-parallel compatibility contract:
  * storage vocabulary is legacy-compatible lowercase (draft/active/...)
    so legacy ORM readers (attendance BC) keep working on DDD-written rows
  * equivalence reads: draft->PENDING, graduated->COMPLETED (§7.4)
  * GroupAssignment history is aggregate-owned and persisted (§6.6)
  * open-enrollment invariant via has_open_for_student_subject (§6.5)
  * tenant scoping (ID-008A F4) + unscoped-write refusal
"""

from __future__ import annotations

from sqlalchemy import select

from app.domains.enrollment.entities.enrollment import Enrollment
from app.domains.enrollment.entities.group_assignment import GroupAssignment
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.enrollment.enrollment_mapper import (
    status_from_storage,
    status_to_storage,
)
from app.models.enrollment import (
    Enrollment as LegacyEnrollment,
)
from app.models.enrollment import (
    EnrollmentStatus as LegacyEnrollmentStatus,
)


def _create(**overrides) -> Enrollment:
    kwargs = {
        "student_id": "s1",
        "subject_id": "subj-1",
        "program_id": "prog-1",
        "level_id": "lvl-1",
        "level_code": "LVL-1",
        "tenant_id": "tenant-1",
        "group_id": "g1",
    }
    kwargs.update(overrides)
    return Enrollment.create(**kwargs)


class TestStatusVocabularyParity:
    def test_all_ddd_states_map_to_legacy_name_tokens(self):
        expected = {
            "PENDING": "PENDING",
            "WAITING_PLACEMENT": "WAITING_PLACEMENT",
            "WAITING_PAYMENT": "WAITING_PAYMENT",
            "ACTIVE": "ACTIVE",
            "PAUSED": "PAUSED",
            "PROMOTED": "PROMOTED",
            "TRANSFERRED": "TRANSFERRED",
            "WITHDRAWN": "WITHDRAWN",
            "FAILED": "FAILED",
            "CANCELLED": "CANCELLED",
            "COMPLETED": "COMPLETED",
        }
        for state, token in expected.items():
            assert status_to_storage(state) == token
            assert status_from_storage(token) == state

    def test_ddd_states_are_members_of_legacy_enum(self):
        for token in ("PENDING", "PROMOTED", "WITHDRAWN", "FAILED"):
            assert token in LegacyEnrollmentStatus.__members__

    def test_draft_reads_as_pending(self):
        assert status_from_storage("DRAFT") == EnrollmentStatus.PENDING

    def test_graduated_reads_as_completed(self):
        assert status_from_storage("GRADUATED") == EnrollmentStatus.COMPLETED

    def test_terminal_storage_set_covers_both_vocabularies(self):
        from app.infrastructure.persistence.enrollment.enrollment_mapper import (
            TERMINAL_STORAGE_STATUSES,
        )

        for token in TERMINAL_STORAGE_STATUSES:
            assert status_from_storage(token) in EnrollmentStatus.terminal_statuses()


class TestStatusFromStorageLegacyEnumMemberProductionPath:
    """F7 regression — reproduce the SQLAlchemy production input type.

    The Core enrollment table binds the legacy Python enum, so ``row["status"]``
    arrives as a ``LegacyEnrollmentStatus`` member rather than a plain storage
    string. The read mapper must translate that member through its uppercase
    name into the DDD/API status vocabulary.
    """

    def test_waiting_placement_member_maps_to_uppercase_domain_status(self):
        mapped = status_from_storage(LegacyEnrollmentStatus.WAITING_PLACEMENT)
        assert mapped == EnrollmentStatus.WAITING_PLACEMENT
        assert not isinstance(mapped, LegacyEnrollmentStatus)

    def test_waiting_payment_member_maps_to_uppercase_domain_status(self):
        mapped = status_from_storage(LegacyEnrollmentStatus.WAITING_PAYMENT)
        assert mapped == EnrollmentStatus.WAITING_PAYMENT
        assert not isinstance(mapped, LegacyEnrollmentStatus)

    def test_transferred_member_maps_to_uppercase_domain_status(self):
        mapped = status_from_storage(LegacyEnrollmentStatus.TRANSFERRED)
        assert mapped == EnrollmentStatus.TRANSFERRED
        assert not isinstance(mapped, LegacyEnrollmentStatus)

    def test_intentional_legacy_equivalence_members_are_preserved(self):
        assert (
            status_from_storage(LegacyEnrollmentStatus.DRAFT)
            == EnrollmentStatus.PENDING
        )
        assert (
            status_from_storage(LegacyEnrollmentStatus.GRADUATED)
            == EnrollmentStatus.COMPLETED
        )

    def test_every_legacy_member_maps_to_valid_uppercase_domain_status(self):
        expected = {
            LegacyEnrollmentStatus.DRAFT: EnrollmentStatus.PENDING,
            LegacyEnrollmentStatus.WAITING_PLACEMENT: EnrollmentStatus.WAITING_PLACEMENT,
            LegacyEnrollmentStatus.WAITING_PAYMENT: EnrollmentStatus.WAITING_PAYMENT,
            LegacyEnrollmentStatus.ACTIVE: EnrollmentStatus.ACTIVE,
            LegacyEnrollmentStatus.PAUSED: EnrollmentStatus.PAUSED,
            LegacyEnrollmentStatus.COMPLETED: EnrollmentStatus.COMPLETED,
            LegacyEnrollmentStatus.CANCELLED: EnrollmentStatus.CANCELLED,
            LegacyEnrollmentStatus.TRANSFERRED: EnrollmentStatus.TRANSFERRED,
            LegacyEnrollmentStatus.GRADUATED: EnrollmentStatus.COMPLETED,
            LegacyEnrollmentStatus.PENDING: EnrollmentStatus.PENDING,
            LegacyEnrollmentStatus.PROMOTED: EnrollmentStatus.PROMOTED,
            LegacyEnrollmentStatus.WITHDRAWN: EnrollmentStatus.WITHDRAWN,
            LegacyEnrollmentStatus.FAILED: EnrollmentStatus.FAILED,
        }

        for member, domain_status in expected.items():
            mapped = status_from_storage(member)
            assert mapped == domain_status
            assert mapped in EnrollmentStatus.valid_statuses()
            assert mapped == mapped.upper()
            assert not isinstance(mapped, LegacyEnrollmentStatus)

    def test_write_filter_tokens_for_regressed_states_remain_uppercase(self):
        assert (
            status_to_storage(EnrollmentStatus.WAITING_PLACEMENT)
            == "WAITING_PLACEMENT"
        )
        assert (
            status_to_storage(EnrollmentStatus.WAITING_PAYMENT)
            == "WAITING_PAYMENT"
        )
        assert status_to_storage(EnrollmentStatus.TRANSFERRED) == "TRANSFERRED"


class TestLegacyReaderParity:
    """The attendance BC reads enrollments via the legacy ORM model — DDD
    rows must be legible with correct status/tenant/version semantics."""

    def test_legacy_orm_reads_ddd_written_row(self, repo, session):
        enrollment = _create()
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        row = session.execute(
            select(LegacyEnrollment).where(LegacyEnrollment.id == str(enrollment.id))
        ).scalar_one()
        assert row.status == LegacyEnrollmentStatus.PENDING
        assert row.tenant_id == "tenant-1"
        assert row.school_id == "tenant-1"
        assert row.version == 1
        assert row.current_group_id == "g1"


class TestGroupAssignmentPersistence:
    def test_assignment_saved_on_create(self, repo, session):
        enrollment = _create()
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        assignments = repo.list_assignments(enrollment.id)
        assert len(assignments) == 1
        assert assignments[0].group_id == "g1"
        assert assignments[0].is_active

    def test_reassignment_persists_history(self, repo, session):
        enrollment = _create()
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        loaded = repo.get_by_id(enrollment.id)
        loaded.assign_group("g2")
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(enrollment.id)
        assert reloaded.group_id == "g2"
        assert len(reloaded.group_assignments) == 2
        assert reloaded.group_assignments[0].ended_at is not None
        assert reloaded.group_assignments[1].is_active
        assert reloaded.version == 2

    def test_assignment_rows_carry_tenant_id(self, repo, session):
        enrollment = _create()
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        from app.models.enrollment_group_assignment import (
            EnrollmentGroupAssignment,
        )

        row = session.execute(
            select(EnrollmentGroupAssignment).where(
                EnrollmentGroupAssignment.enrollment_id == str(enrollment.id)
            )
        ).scalar_one()
        assert row.tenant_id == "tenant-1"


class TestOpenEnrollmentInvariantPersistence:
    def test_has_open_returns_true_for_open(self, repo, session):
        enrollment = _create()
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        assert (
            repo.has_open_for_student_subject("tenant-1", "s1", "subj-1") is True
        )

    def test_has_open_returns_false_after_terminal(self, repo, session):
        enrollment = _create()
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        loaded = repo.get_by_id(enrollment.id)
        loaded.activate()
        loaded.pull_events()
        loaded.complete()
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        assert (
            repo.has_open_for_student_subject("tenant-1", "s1", "subj-1") is False
        )

    def test_has_open_ignores_other_subjects_and_tenants(self, repo, session):
        enrollment = _create()
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        assert repo.has_open_for_student_subject("tenant-1", "s1", "subj-2") is False
        assert repo.has_open_for_student_subject("tenant-2", "s1", "subj-1") is False
        assert repo.has_open_for_student_subject("tenant-1", "s2", "subj-1") is False


class TestTenantScoping:
    def test_cross_tenant_lookup_returns_none(self, repo, session):
        enrollment = _create()
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        other = __import__(
            "app.infrastructure.persistence.enrollment.enrollment_repository",
            fromlist=["SqlAlchemyEnrollmentRepository"],
        ).SqlAlchemyEnrollmentRepository(session, tenant_id="tenant-2")
        assert other.get_by_id(enrollment.id) is None

    def test_unscoped_add_refused(self, session):
        from app.infrastructure.persistence.enrollment.enrollment_repository import (
            SqlAlchemyEnrollmentRepository,
        )

        unscoped = SqlAlchemyEnrollmentRepository(session)
        try:
            unscoped.add(_create())
        except ValueError as exc:
            assert "tenant_id" in str(exc)
        else:  # pragma: no cover
            raise AssertionError("unscoped add must raise ValueError")

    def test_version_conflict_after_assign_group(self, repo, session):
        enrollment = _create()
        enrollment.pull_events()
        repo.add(enrollment)
        session.flush()

        e1 = repo.get_by_id(enrollment.id)
        e2 = repo.get_by_id(enrollment.id)
        e1.assign_group("g2")
        e1.pull_events()
        repo.update(e1)
        session.flush()

        try:
            e2.assign_group("g3")
            e2.pull_events()
            repo.update(e2)
        except ConflictError:
            pass
        else:  # pragma: no cover
            raise AssertionError("stale write must raise ConflictError")

    def test_list_by_status_new_vocab(self, repo):
        e1 = _create(initial_status="WAITING_PLACEMENT", group_id=None)
        e1.pull_events()
        e2 = _create(initial_status="WAITING_PAYMENT")
        e2.pull_events()
        repo.add(e1)
        repo.add(e2)

        waiting = repo.list_by_status("WAITING_PLACEMENT")
        assert len(waiting) == 1
        assert waiting[0].id == e1.id
        assert waiting[0].group_id is None

    def test_group_assignment_entity_is_exported(self):
        assert GroupAssignment is not None
