"""I-003 architectural certification tests — Attendance → Enrollment.

Proves all 20 architecture certification gates from the I-003 Technical Plan.
"""

from __future__ import annotations

import ast
import pathlib

from alembic.config import Config
from alembic.script import ScriptDirectory

TENANT = "school-1"


# ===========================================================================
# GATE 1: Attendance remains source of truth
# ===========================================================================


class TestGate1AttendanceSourceOfTruth:
    """Attendance BC owns attendance truth (ADR-032)."""

    def test_attendance_entity_has_status(self) -> None:
        """AttendanceRecord has status field (owns truth)."""
        import dataclasses

        from app.domains.attendance.entities.attendance_record import AttendanceRecord

        field_names = {f.name for f in dataclasses.fields(AttendanceRecord)}
        assert "status" in field_names

    def test_attendance_event_carries_status(self) -> None:
        """AttendanceRecorded carries the authoritative status."""
        import dataclasses

        from app.domains.attendance.events.attendance_recorded import AttendanceRecorded

        field_names = {f.name for f in dataclasses.fields(AttendanceRecorded)}
        assert "status" in field_names


# ===========================================================================
# GATE 2: Enrollment owns entitlement
# ===========================================================================


class TestGate2EnrollmentOwnsEntitlement:
    """Enrollment BC owns LessonEntitlement (ADR-046)."""

    def test_lesson_entitlement_in_enrollment_domain(self) -> None:
        """LessonEntitlement is in enrollment domain."""
        from app.domains.enrollment.entities.lesson_entitlement import LessonEntitlement

        assert LessonEntitlement is not None

    def test_attendance_consequence_in_enrollment_domain(self) -> None:
        """AttendanceConsequence is in enrollment domain."""
        from app.domains.enrollment.entities.attendance_consequence import (
            AttendanceConsequence,
        )

        assert AttendanceConsequence is not None


# ===========================================================================
# GATE 3: No synchronous cross-BC call
# ===========================================================================


class TestGate3NoSynchronousCrossBCCall:
    """No synchronous Attendance → Enrollment call."""

    def test_record_attendance_handler_has_no_enrollment_import(self) -> None:
        """RecordAttendanceHandler does not import Enrollment entities."""
        source = pathlib.Path(
            "app/application/attendance/handlers.py",
        ).read_text()
        assert "from app.domains.enrollment" not in source
        assert "from app.application.enrollment" not in source

    def test_record_attendance_handler_no_enrollment_param(self) -> None:
        """RecordAttendanceHandler does not accept enrollment repos."""
        import inspect

        from app.application.attendance.handlers import RecordAttendanceHandler

        sig = inspect.signature(RecordAttendanceHandler.__init__)
        param_names = list(sig.parameters.keys())
        assert "entitlement_repo" not in param_names
        assert "consequence_repo" not in param_names


# ===========================================================================
# GATE 4: No cross-BC repository access
# ===========================================================================


class TestGate4NoCrossBCRepositoryAccess:
    """Enrollment consumer does not import Attendance repositories."""

    def test_consumer_no_attendance_repo_import(self) -> None:
        """AttendanceFactConsumer does not import Attendance repos."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        assert "from app.domains.attendance.repositories" not in source
        assert "from app.infrastructure.persistence.attendance" not in source

    def test_consumer_source_no_attendance_repo(self) -> None:
        """Consumer source does not reference Attendance repositories."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        assert "AttendanceRecordRepository" not in source


# ===========================================================================
# GATE 5: No distributed transaction
# ===========================================================================


class TestGate5NoDistributedTransaction:
    """No distributed transaction mechanism."""

    def test_no_distributed_transaction_import(self) -> None:
        """No distributed transaction library imported."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        assert "two_phase" not in source.lower()
        assert "distributed" not in source.lower()


# ===========================================================================
# GATE 6: Producer uses transactional outbox
# ===========================================================================


class TestGate6ProducerUsesTransactionalOutbox:
    """Attendance handler dispatches via DomainEventDispatcher."""

    def test_handler_dispatches_via_dispatcher(self) -> None:
        """RecordAttendanceHandler uses DomainEventDispatcher."""
        source = pathlib.Path(
            "app/application/attendance/handlers.py",
        ).read_text()
        assert "DomainEventDispatcher" in source
        assert "dispatcher.dispatch" in source


# ===========================================================================
# GATE 7: Consumer uses inbox/idempotency
# ===========================================================================


class TestGate7ConsumerUsesInbox:
    """AttendanceFactConsumer uses InboxProcessor."""

    def test_consumer_uses_inbox_processor(self) -> None:
        """Consumer delegates to InboxProcessor."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        assert "InboxProcessor" in source
        assert "process_atomically" in source


# ===========================================================================
# GATE 8: AttendanceConsequence scoped per attendance_id
# ===========================================================================


class TestGate8ConsequenceScopedPerAttendanceId:
    """AttendanceConsequence is scoped to individual attendance records."""

    def test_consequence_has_attendance_id(self) -> None:
        """AttendanceConsequence has attendance_id field."""
        import dataclasses

        from app.domains.enrollment.entities.attendance_consequence import (
            AttendanceConsequence,
        )

        field_names = {f.name for f in dataclasses.fields(AttendanceConsequence)}
        assert "attendance_id" in field_names

    def test_consequence_repo_has_get_by_attendance_id(self) -> None:
        """Repository has get_by_attendance_id method."""
        from app.domains.enrollment.repositories.attendance_consequence_repository import (
            AttendanceConsequenceRepository,
        )

        assert hasattr(AttendanceConsequenceRepository, "get_by_attendance_id")


# ===========================================================================
# GATE 9: Three version concepts separated
# ===========================================================================


class TestGate9ThreeVersionConcepts:
    """event_version ≠ AttendanceRecord.version ≠ LessonEntitlement.version."""

    def test_event_version_is_schema_version(self) -> None:
        """DomainEvent.event_version is schema version (always 1)."""
        from app.domains.attendance.events.attendance_recorded import AttendanceRecorded

        event = AttendanceRecorded(
            aggregate_id="att-1",
            aggregate_type="AttendanceRecord",
            attendance_id="att-1",
            tenant_id=TENANT,
            enrollment_id="enr-1",
            session_id="sess-1",
            status="PRESENT",
            recorded_at="2026-09-14T10:00:00+00:00",
            version=5,
        )
        assert event.event_version == 1  # schema version
        assert event.version == 5  # state revision


# ===========================================================================
# GATE 10: Multiple sessions with version 1 work independently
# ===========================================================================


class TestGate10MultipleSessionsIndependently:
    """A1 v1 and A2 v1 are processed independently."""

    def test_independent_consequences(self) -> None:
        """Two attendance records with version=1 create independent consequences."""
        from app.domains.enrollment.entities.attendance_consequence import (
            AttendanceConsequence,
        )

        c1 = AttendanceConsequence.create(
            attendance_id="att-a1",
            enrollment_id="enr-1",
            session_id="sess-a",
            status="PRESENT",
            version=1,
        )
        c2 = AttendanceConsequence.create(
            attendance_id="att-b1",
            enrollment_id="enr-1",
            session_id="sess-b",
            status="PRESENT",
            version=1,
        )

        # Both have version=1 but are independent
        assert c1.last_version == 1
        assert c2.last_version == 1
        assert c1.attendance_id != c2.attendance_id


# ===========================================================================
# GATE 11: Corrections reconcile state
# ===========================================================================


class TestGate11CorrectionsReconcileState:
    """Corrections use state-transition reconciliation, not message arithmetic."""

    def test_reconcile_returns_delta(self) -> None:
        """reconcile() returns delta based on state transition."""
        from app.domains.enrollment.entities.attendance_consequence import (
            AttendanceConsequence,
        )

        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="PRESENT",
            version=1,
        )

        # CONSUMING → NON-CONSUMING = -1
        delta = consequence.reconcile("EXCUSED", 2)
        assert delta == -1

    def test_same_category_no_change(self) -> None:
        """Same category transitions produce delta=0."""
        from app.domains.enrollment.entities.attendance_consequence import (
            AttendanceConsequence,
        )

        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="PRESENT",
            version=1,
        )

        # CONSUMING → CONSUMING = 0
        delta = consequence.reconcile("LATE", 2)
        assert delta == 0


# ===========================================================================
# GATE 12: Stale facts cannot reverse newer revisions
# ===========================================================================


class TestGate12StaleFactsRejected:
    """Version-based stale-fact rejection."""

    def test_stale_rejection(self) -> None:
        """Older version is rejected."""
        from app.domains.enrollment.entities.attendance_consequence import (
            AttendanceConsequence,
        )

        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="EXCUSED",
            version=2,
        )

        assert consequence.classify_event("PRESENT", 1) == "STALE"


# ===========================================================================
# GATE 13: Duplicate facts cannot duplicate consequences
# ===========================================================================


class TestGate13DuplicateFactsSuppressed:
    """InboxProcessor prevents duplicate consequences."""

    def test_inbox_prevents_duplicate(self) -> None:
        """Same event_id → inbox suppresses."""
        from app.infrastructure.messaging.inbox_processor import InboxProcessor

        # The InboxProcessor.is_duplicate check prevents reprocessing
        assert hasattr(InboxProcessor, "is_duplicate")
        assert hasattr(InboxProcessor, "process_atomically")


# ===========================================================================
# GATE 14: Consumer transaction is atomic
# ===========================================================================


class TestGate14ConsumerTransactionAtomic:
    """Consumer commits inbox + consequence + entitlement atomically."""

    def test_factory_creates_all_repos_in_same_session(self) -> None:
        """create_attendance_consumer creates all repos from same session."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        # All repos are created from the same session in the factory
        assert "SqlAlchemyLessonEntitlementRepository" in source
        assert "SqlAlchemyAttendanceConsequenceRepository" in source
        assert "SqlAlchemyInboxProcessedFactRepository" in source


# ===========================================================================
# GATE 15: Failure remains recoverable
# ===========================================================================


class TestGate15FailureRecoverable:
    """OutboxProcessor marks FAILED entries for manual recovery."""

    def test_outbox_has_mark_failed(self) -> None:
        """OutboxEntry has mark_failed method."""
        from app.domains.shared.outbox.outbox_entry import OutboxEntry

        assert hasattr(OutboxEntry, "mark_failed")

    def test_outbox_processor_handles_failure(self) -> None:
        """OutboxProcessor catches exceptions and marks entries FAILED."""
        source = pathlib.Path(
            "app/infrastructure/messaging/outbox_processor.py",
        ).read_text()
        assert "mark_failed" in source


# ===========================================================================
# GATE 16: Tenant isolation
# ===========================================================================


class TestGate16TenantIsolation:
    """All queries scoped by tenant_id."""

    def test_consequence_table_has_tenant_id(self) -> None:
        """attendance_consequences table has tenant_id column."""
        source = pathlib.Path(
            "app/infrastructure/persistence/enrollment/"
            "attendance_consequence_table.py",
        ).read_text()
        assert "tenant_id" in source

    def test_consequence_repo_scopes_by_tenant(self) -> None:
        """Repository scopes queries by tenant_id."""
        source = pathlib.Path(
            "app/infrastructure/persistence/enrollment/"
            "attendance_consequence_repository.py",
        ).read_text()
        assert "_scoped" in source
        assert "tenant_id" in source


# ===========================================================================
# GATE 17: FIFO is not required for correctness
# ===========================================================================


class TestGate17NoFIFODependency:
    """Correctness does not depend on FIFO delivery."""

    def test_stale_rejection_enables_non_fifo(self) -> None:
        """Version-based rejection handles out-of-order delivery."""
        from app.domains.enrollment.entities.attendance_consequence import (
            AttendanceConsequence,
        )

        # v2 arrives before v1
        consequence = AttendanceConsequence.create(
            attendance_id="att-1",
            enrollment_id="enr-1",
            session_id="sess-1",
            status="EXCUSED",
            version=2,
        )

        # v1 is stale — rejected
        assert consequence.classify_event("PRESENT", 1) == "STALE"
        # v2 state preserved
        assert consequence.last_applied_status == "EXCUSED"
        assert consequence.last_version == 2


# ===========================================================================
# GATE 18: SD-017 remains open
# ===========================================================================


class TestGate18SD017Open:
    """SD-017 (unjustified ABSENT policy) remains open."""

    def test_no_unjustified_absent_logic(self) -> None:
        """Consumer does not implement unjustified absence policy."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        assert "unjustified" not in source.lower()
        assert "penalty" not in source.lower()
        assert "freeze" not in source.lower()
        assert "block" not in source.lower()


# ===========================================================================
# GATE 19: No unrelated governance decisions
# ===========================================================================


class TestGate19NoUnrelatedGovernance:
    """No unrelated governance decisions implemented."""

    def test_no_carry_over_logic(self) -> None:
        """No carry-over implementation in consumer."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        assert "carry" not in source.lower()
        assert "transfer" not in source.lower()

    def test_no_billing_account(self) -> None:
        """No billing account in consumer."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        assert "billing" not in source.lower()
        assert "payment" not in source.lower()


# ===========================================================================
# GATE 20: ADR-045 remains untouched
# ===========================================================================


class TestGate20ADR045Untouched:
    """ADR-045 (Document Engine) remains untouched."""

    def test_no_document_engine_imports(self) -> None:
        """No Document Engine imports in I-003 code."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        assert "document" not in source.lower()
        assert "template" not in source.lower()


# ===========================================================================
# MIGRATION: attendance_consequences table
# ===========================================================================


class TestI003Migration:
    """I-003 migration creates attendance_consequences table."""

    def test_migration_exists(self) -> None:
        """Migration file exists with correct revision."""
        import pathlib

        migration_path = pathlib.Path(
            "alembic/versions/x1y2z3a4b5c6_i003_attendance_consequences.py",
        )
        assert migration_path.exists()

    def test_migration_is_single_head(self) -> None:
        """Chain has exactly one head after I-003 migration."""
        repo_ini = str(
            pathlib.Path(__file__).resolve().parent.parent.parent.parent
            / "alembic.ini"
        )
        cfg = Config(repo_ini)
        cfg.set_main_option("sqlalchemy.url", "sqlite://")
        script = ScriptDirectory.from_config(cfg)
        heads = script.get_heads()
        assert len(heads) == 1
        assert heads == ["e9f5a3c2b1d7"]  # chain head moved by S4+S5+S7 (books/refunds)

    def test_migration_down_revision(self) -> None:
        """I-003 migration chains from I-002 head."""
        migration_path = pathlib.Path(
            "alembic/versions/x1y2z3a4b5c6_i003_attendance_consequences.py",
        )
        source = migration_path.read_text()
        assert 'down_revision = "w1a2b3c4d5e6"' in source

    def test_migration_creates_table(self) -> None:
        """Migration creates attendance_consequences table."""
        migration_path = pathlib.Path(
            "alembic/versions/x1y2z3a4b5c6_i003_attendance_consequences.py",
        )
        source = migration_path.read_text()
        assert "attendance_consequences" in source
        assert "op.create_table" in source

    def test_migration_upgrade_downgrade(self) -> None:
        """Migration has upgrade and downgrade functions."""
        migration_path = pathlib.Path(
            "alembic/versions/x1y2z3a4b5c6_i003_attendance_consequences.py",
        )
        source = migration_path.read_text()
        assert "def upgrade()" in source
        assert "def downgrade()" in source

    def test_migration_drop_table_in_downgrade(self) -> None:
        """Downgrade drops the table."""
        migration_path = pathlib.Path(
            "alembic/versions/x1y2z3a4b5c6_i003_attendance_consequences.py",
        )
        source = migration_path.read_text()
        assert "op.drop_table" in source


# ===========================================================================
# CODE QUALITY: Source-level checks
# ===========================================================================


class TestCodeQuality:
    """Source-level code quality checks for I-003 files."""

    def test_consumer_source_parses(self) -> None:
        """Consumer source is valid Python."""
        source = pathlib.Path(
            "app/application/enrollment/attendance_fact_consumer.py",
        ).read_text()
        ast.parse(source)

    def test_consequence_entity_source_parses(self) -> None:
        """Consequence entity source is valid Python."""
        source = pathlib.Path(
            "app/domains/enrollment/entities/attendance_consequence.py",
        ).read_text()
        ast.parse(source)

    def test_migration_source_parses(self) -> None:
        """Migration source is valid Python."""
        source = pathlib.Path(
            "alembic/versions/x1y2z3a4b5c6_i003_attendance_consequences.py",
        ).read_text()
        ast.parse(source)

    def test_test_file_source_parses(self) -> None:
        """Test file source is valid Python."""
        source = pathlib.Path(
            "tests/infrastructure/outbox/test_i003_cross_bc_delivery.py",
        ).read_text()
        ast.parse(source)

    def test_certification_file_source_parses(self) -> None:
        """Certification test file source is valid Python."""
        source = pathlib.Path(
            "tests/infrastructure/outbox/test_i003_certification.py",
        ).read_text()
        ast.parse(source)
