"""ADR-045 T5 — Payment Receipt tests: Finance integration end-to-end
(record payment via the EXISTING Finance mechanism → confirm → generate
receipt → verify against Finance → render-failure no-rollback → retry →
idempotency), numbering disabled/enabled, tenant isolation, historical
preservation."""

from __future__ import annotations

import json
from datetime import date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.document_engine.receipt_handlers import (
    ConfigureReceiptCommand,
    ConfigureReceiptHandler,
    DownloadReceiptCommand,
    DownloadReceiptHandler,
    GenerateReceiptCommand,
    GenerateReceiptHandler,
    GetReceiptConfigHandler,
    ListReceiptsHandler,
)
from app.domains.document_engine.entities.template import Template
from app.domains.document_engine.entities.template_version import (
    TemplateDefinition,
    TemplateVersion,
)
from app.infrastructure.persistence.document_engine.official_document_repositories import (
    SqlAlchemyDocumentAuditRepository,
    SqlAlchemyOfficialDocumentRepository,
    SqlAlchemyOfficialDocumentSnapshotRepository,
)
from app.infrastructure.persistence.document_engine.receipt_config_repository import (
    SqlAlchemyReceiptConfigRepository,
)
from app.infrastructure.persistence.document_engine.repositories import (
    SqlAlchemyGenerationRequestRepository,
)
from app.infrastructure.persistence.document_engine.template_repositories import (
    SqlAlchemyTemplateDefinitionRepository,
    SqlAlchemyTemplateRepository,
    SqlAlchemyTemplateVersionRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.infrastructure.storage import FilesystemDocumentStorage

RECEIPT_BODY = (
    "<html><body><h1>Payment Receipt</h1>"
    "<p>{{ data.student_name }}</p>"
    "<p>{{ data.amount }} {{ data.currency }}</p>"
    "<p>Method: {{ data.method }}</p>"
    "<p>{{ data.payment_id }}</p>"
    "{% if data.receipt_number %}<p>No: {{ data.receipt_number }}</p>{% endif %}"
    "</body></html>"
)
RECEIPT_SCHEMA = {
    "payment_id": {"type": "str"},
    "invoice_id": {"type": "str"},
    "invoice_number": {"type": "str", "nullable": True},
    "invoice_status": {"type": "str", "nullable": True},
    "amount": {"type": "decimal"},
    "method": {"type": "str"},
    "reference": {"type": "str", "nullable": True},
    "paid_at": {"type": "datetime"},
    "currency": {"type": "str", "nullable": True},
    "contract_id": {"type": "str", "nullable": True},
    "enrollment_id": {"type": "str", "nullable": True},
    "student_name": {"type": "str", "nullable": True},
    "receipt_number": {"type": "str", "nullable": True},
}
LOCALES = {"en": {"direction": "ltr", "default": True}}


@pytest.fixture
def engine(tmp_path):
    engine = create_engine("sqlite:///:memory:")
    from app.db.base import Base

    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def session(engine):
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()


@pytest.fixture
def storage(tmp_path):
    return FilesystemDocumentStorage(str(tmp_path / "docs"))


def _publish_next_version(session, template_id: str, body: str, tenant="tenant-a") -> int:
    """Create + publish the NEXT version of an existing template
    (substantive change = new version, ADR-044 Q10-Q12)."""
    versions = SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant)
    definitions = SqlAlchemyTemplateDefinitionRepository(session, tenant_id=tenant)
    number = versions.next_number(template_id)
    version = TemplateVersion.create(tenant_id=tenant, template_id=template_id, number=number)
    definition = TemplateDefinition.create(
        tenant_id=tenant, version_id=version.id,
        body_html=body,
        allowed_schema=RECEIPT_SCHEMA,
        bindings={},
        output_capabilities=["html"],
        asset_refs=[],
        localization_variants=LOCALES,
    )
    versions.add(version)
    definitions.add(definition)
    session.commit()
    version = versions.get_by_number(template_id, number)
    version.attach_definition(definition.id)
    version.publish()
    versions.update(version)
    session.commit()
    return number


def _make_receipt_template(session, tenant="tenant-a", body=RECEIPT_BODY, version_number=1):
    templates = SqlAlchemyTemplateRepository(session, tenant_id=tenant)
    template = Template.create(tenant_id=tenant, code="receipt", name="Receipt")
    templates.add(template)
    versions = SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant)
    definitions = SqlAlchemyTemplateDefinitionRepository(session, tenant_id=tenant)
    version = TemplateVersion.create(tenant_id=tenant, template_id=template.id, number=version_number)
    definition = TemplateDefinition.create(
        tenant_id=tenant, version_id=version.id,
        body_html=body,
        allowed_schema=RECEIPT_SCHEMA,
        bindings={},
        output_capabilities=["html"],
        asset_refs=[],
        localization_variants=LOCALES,
    )
    versions.add(version)
    definitions.add(definition)
    session.commit()
    version = versions.get_by_number(template.id, version_number)
    version.attach_definition(definition.id)
    version.publish()
    versions.update(version)
    session.commit()
    return template.id, version_number


def _seed_finance(session, tenant="tenant-a", payment_id="pay-1"):
    """Create the Finance chain via the ORM models: school → student →
    enrollment → contract → invoice → payment (the existing mechanism)."""
    from app.models.billing import FinancialContract, Invoice, Payment
    from app.models.enrollment import Enrollment
    from app.models.school import School
    from app.models.student import Student

    school = School(
        id=tenant, name="School", code=f"SCH-{tenant[-1]}", email=f"{tenant}@x.com",
        language="en", timezone="UTC", currency="DZD", subscription_plan="FREE",
        is_active=True,
    )
    student = Student(
        id="stu-1", school_id=tenant, student_code="STU-1",
        first_name="Ann", last_name="Applicant", gender="FEMALE",
    )
    enrollment = Enrollment(
        id="enr-1", school_id=tenant, tenant_id=tenant, version=1,
        student_id="stu-1", subject_id="s", program_id="p", level_id="l",
        level_code="L1", level_name="Level 1", status="ACTIVE",
    )
    contract = FinancialContract(
        id="ctr-1", school_id=tenant, tenant_id=tenant, version=1,
        enrollment_id="enr-1", currency="DZD", base_amount=1200,
        discount_amount=0, registration_fee=0, status="ACTIVE",
    )
    invoice = Invoice(
        id="inv-1", school_id=tenant, tenant_id=tenant, version=1,
        contract_id="ctr-1", number="INV-1", due_date=date(2026, 9, 1),
        amount=1200, balance=1200, status="PENDING",
    )
    session.add_all([school, student, enrollment, contract, invoice])
    session.commit()
    payment = Payment(
        id=payment_id, school_id=tenant, tenant_id=tenant, version=1,
        invoice_id="inv-1", amount=1200, method="CASH",
        reference="ref-1", paid_at=datetime(2026, 9, 1, 10, 0, 0),
    )
    session.add(payment)
    session.commit()
    return payment_id


def _handler(session, storage, tenant="tenant-a"):
    return GenerateReceiptHandler(
        SqlAlchemyReceiptConfigRepository(session, tenant_id=tenant),
        SqlAlchemyOfficialDocumentRepository(session, tenant_id=tenant),
        SqlAlchemyOfficialDocumentSnapshotRepository(session, tenant_id=tenant),
        SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant),
        SqlAlchemyTemplateDefinitionRepository(session, tenant_id=tenant),
        SqlAlchemyGenerationRequestRepository(session, tenant_id=tenant),
        SqlAlchemyDocumentAuditRepository(session, tenant_id=tenant),
        storage, SessionUnitOfWork(session), session,
    )


def _configure(session, template_id, version, tenant="tenant-a", numbering=False, prefix="REC-"):
    result = ConfigureReceiptHandler(
        SqlAlchemyReceiptConfigRepository(session, tenant_id=tenant),
        SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant),
        SessionUnitOfWork(session),
    ).handle(
        ConfigureReceiptCommand(
            tenant_id=tenant, template_id=template_id, template_version=version,
            numbering_enabled=numbering, numbering_prefix=prefix,
        )
    )
    assert result.is_success, result.error_or_none()
    return result.unwrap()


def _payments(session) -> list:
    from app.models.billing import Payment

    return list(session.query(Payment))


class TestFinanceIntegration:
    def test_confirmed_payment_generates_receipt_matching_finance(self, session, storage):
        _seed_finance(session)
        template_id, version = _make_receipt_template(session)
        _configure(session, template_id, version)
        result = _handler(session, storage).handle(
            GenerateReceiptCommand(
                tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1",
            )
        )
        assert result.is_success, result.error_or_none()
        receipt = result.unwrap()
        assert receipt.document_type == "payment_receipt"
        assert receipt.source_ref == "pay-1"
        assert receipt.sha256
        # receipt data matches authoritative Finance data
        from app.domains.document_engine.value_objects import StorageKey

        artifact = storage.retrieve("tenant-a", StorageKey.parse(receipt.artifact_storage_key))
        assert b"Ann Applicant" in artifact
        assert b"1200" in artifact
        assert b"CASH" in artifact
        # snapshot captures config + payment context
        _, snapshots, _ = (
            SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a"),
            SqlAlchemyOfficialDocumentSnapshotRepository(session, tenant_id="tenant-a"),
            None,
        )
        snapshot = snapshots.get_by_document("tenant-a", receipt.id)
        assert snapshot is not None
        assert json.loads(snapshot.parameters)["payment_id"] == "pay-1"
        assert json.loads(snapshot.source_context)["data_source_code"] == "finance.receipt_data"

    def test_finance_unchanged_after_generation(self, session, storage):
        _seed_finance(session)
        template_id, version = _make_receipt_template(session)
        _configure(session, template_id, version)
        before = _payments(session)
        assert len(before) == 1
        assert before[0].amount == 1200
        result = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1")
        )
        assert result.is_success
        after = _payments(session)
        assert len(after) == 1
        assert after[0].amount == 1200
        assert after[0].paid_at == before[0].paid_at
        assert after[0].reference == "ref-1"

    def test_payment_not_found(self, session, storage):
        _seed_finance(session)
        template_id, version = _make_receipt_template(session)
        _configure(session, template_id, version)
        result = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="ghost", idempotency_key="rc-1")
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_cross_tenant_payment_rejected(self, session, storage):
        _seed_finance(session, tenant="tenant-a", payment_id="pay-1")
        template_id, version = _make_receipt_template(session, tenant="tenant-b")
        _configure(session, template_id, version, tenant="tenant-b")
        # tenant B cannot generate a receipt from tenant A's payment
        result = _handler(session, storage, tenant="tenant-b").handle(
            GenerateReceiptCommand(tenant_id="tenant-b", payment_id="pay-1", idempotency_key="rc-1")
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_config_missing_rejected(self, session, storage):
        _seed_finance(session)
        result = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1")
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"


class TestFailureRetry:
    def test_render_failure_no_finance_rollback_then_retry(self, session, storage):
        _seed_finance(session)
        # template body that fails to compile → render failure at generation
        bad_body = "<html><body>{{ data.missing_required_field }}</body></html>"
        template_id, version = _make_receipt_template(session, body=bad_body)
        _configure(session, template_id, version)
        result = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1")
        )
        assert result.is_failure
        # Finance is STILL committed and unchanged
        payments = _payments(session)
        assert len(payments) == 1 and payments[0].amount == 1200
        # fix the template (new version of the SAME template) and retry safely
        v2 = _publish_next_version(session, template_id, RECEIPT_BODY)
        _configure(session, template_id, v2)
        retry = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1")
        )
        assert retry.is_success, retry.error_or_none()
        # exactly one valid receipt identity for the operation
        receipts = ListReceiptsHandler(
            SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a"),
        ).handle("tenant-a")
        assert len(receipts) == 1

    def test_idempotent_duplicate_returns_same_receipt(self, session, storage):
        _seed_finance(session)
        template_id, version = _make_receipt_template(session)
        _configure(session, template_id, version)
        first = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1")
        )
        assert first.is_success
        second = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1")
        )
        assert second.is_success
        assert second.unwrap().id == first.unwrap().id
        receipts = ListReceiptsHandler(
            SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a"),
        ).handle("tenant-a")
        assert len(receipts) == 1  # no duplicate receipts


class TestNumbering:
    def test_numbering_disabled_generates_without_number(self, session, storage):
        _seed_finance(session)
        template_id, version = _make_receipt_template(session)
        _configure(session, template_id, version, numbering=False)
        receipt = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1")
        ).unwrap()
        from app.domains.document_engine.value_objects import StorageKey

        artifact = storage.retrieve("tenant-a", StorageKey.parse(receipt.artifact_storage_key))
        assert b"No:" not in artifact

    def test_numbering_enabled_controlled_sequence(self, session, storage):
        _seed_finance(session)
        template_id, version = _make_receipt_template(session)
        _configure(session, template_id, version, numbering=True, prefix="REC-")
        r1 = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1")
        ).unwrap()
        r2 = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-2")
        ).unwrap()
        from app.domains.document_engine.value_objects import StorageKey

        a1 = storage.retrieve("tenant-a", StorageKey.parse(r1.artifact_storage_key))
        a2 = storage.retrieve("tenant-a", StorageKey.parse(r2.artifact_storage_key))
        assert b"REC-000001" in a1
        assert b"REC-000002" in a2
        config = GetReceiptConfigHandler(
            SqlAlchemyReceiptConfigRepository(session, tenant_id="tenant-a"),
        ).handle("tenant-a")
        assert config.next_sequence == 3


class TestHistoricalPreservation:
    def test_template_v1_receipt_a_v2_receipt_b(self, session, storage):
        _seed_finance(session)
        template_id, v1 = _make_receipt_template(session, body=RECEIPT_BODY, version_number=1)
        _configure(session, template_id, v1)
        receipt_a = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-a")
        ).unwrap()
        # substantive change → new version of the SAME template
        v2 = _publish_next_version(
            session, template_id,
            RECEIPT_BODY.replace("Payment Receipt", "Payment Receipt v2"),
        )
        _configure(session, template_id, v2)
        receipt_b = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-b")
        ).unwrap()
        _, snapshots, _ = (
            SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a"),
            SqlAlchemyOfficialDocumentSnapshotRepository(session, tenant_id="tenant-a"),
            None,
        )
        snap_a = snapshots.get_by_document("tenant-a", receipt_a.id)
        snap_b = snapshots.get_by_document("tenant-a", receipt_b.id)
        assert snap_a.template_version == 1
        assert snap_b.template_version == 2
        assert "Payment Receipt" in snap_a.template_definition
        assert "Payment Receipt v2" in snap_b.template_definition
        from app.domains.document_engine.value_objects import StorageKey

        artifact_a = storage.retrieve("tenant-a", StorageKey.parse(receipt_a.artifact_storage_key))
        assert b"Payment Receipt v2" not in artifact_a  # A remains V1-associated


class TestDownloadIntegrity:
    def test_download_receipt_original_bytes_and_audit(self, session, storage):
        _seed_finance(session)
        template_id, version = _make_receipt_template(session)
        _configure(session, template_id, version)
        receipt = _handler(session, storage).handle(
            GenerateReceiptCommand(tenant_id="tenant-a", payment_id="pay-1", idempotency_key="rc-1")
        ).unwrap()
        documents = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a")
        audit = SqlAlchemyDocumentAuditRepository(session, tenant_id="tenant-a")
        result = DownloadReceiptHandler(
            documents, audit, storage, SessionUnitOfWork(session),
        ).handle(
            DownloadReceiptCommand(tenant_id="tenant-a", document_id=receipt.id)
        )
        assert result.is_success
        artifact, mime, filename = result.unwrap()
        assert mime == "text/html"
        assert filename.startswith("receipt-")
        assert b"Ann Applicant" in artifact
        events = audit.list_by_document("tenant-a", receipt.id)
        assert [e.event for e in events] == ["receipt.generated", "receipt.downloaded"]
