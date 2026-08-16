"""ADR-045 T4 — Certificate tests: completion contexts (A-D), level
eligibility config (E), completion policy config (F), eligible (G) /
ineligible (H) cases, issue lifecycle (K), revoke (L), reissue (M),
original immutability (N), historical snapshot (O), template V1→A /
V2→B with A preserved (P-R), numbering disabled (S) / enabled (T),
tenant isolation (U), download (V), audit (W), idempotency (X)."""

from __future__ import annotations

import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.document_engine.certificate_handlers import (
    ConfigureCertificatesCommand,
    ConfigureCertificatesHandler,
    CreatePolicyCommand,
    CreatePolicyHandler,
    EvaluateEligibilityCommand,
    EvaluateEligibilityHandler,
)
from app.application.document_engine.certificate_issuance_handlers import (
    CreateCertificateDraftCommand,
    CreateCertificateDraftHandler,
    DownloadCertificateCommand,
    DownloadCertificateHandler,
    GetCertificateHandler,
    IssueCertificateCommand,
    IssueCertificateHandler,
    ReissueCertificateCommand,
    ReissueCertificateHandler,
    RevokeCertificateCommand,
    RevokeCertificateHandler,
)
from app.domains.document_engine.value_objects import StorageKey
from app.domains.document_engine.entities.template import Template
from app.domains.document_engine.entities.template_version import (
    TemplateDefinition,
    TemplateVersion,
)
from app.infrastructure.persistence.document_engine.certificate_repositories import (
    SqlAlchemyCertificateAuditRepository,
    SqlAlchemyCertificateConfigRepository,
    SqlAlchemyCertificateRepository,
    SqlAlchemyCompletionPolicyRepository,
)
from app.infrastructure.persistence.document_engine.official_document_repositories import (
    SqlAlchemyDocumentAuditRepository,
    SqlAlchemyOfficialDocumentRepository,
    SqlAlchemyOfficialDocumentSnapshotRepository,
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

CERT_BODY = (
    "<html><body><h1>Certificate</h1>"
    "<p>{{ data.student_name }}</p>"
    "<p>{{ data.level_name }}</p>"
    "<p>{{ data.achievement_context_type }}</p>"
    "{% if data.certificate_number %}<p>No: {{ data.certificate_number }}</p>{% endif %}"
    "</body></html>"
)
CERT_SCHEMA = {
    "certificate_number": {"type": "str", "nullable": True},
    "achievement_context_type": {"type": "str"},
    "context_ref": {"type": "str"},
    "student_name": {"type": "str", "nullable": True},
    "student_code": {"type": "str", "nullable": True},
    "level_code": {"type": "str", "nullable": True},
    "level_name": {"type": "str", "nullable": True},
    "issued_at": {"type": "datetime"},
}
LOCALES = {"en": {"direction": "ltr", "default": True}}

LEVEL_POLICY = [
    {"type": "enrollment_status", "statuses": ["completed", "graduated", "promoted"]},
    {"type": "level_eligible"},
    {"type": "administrative_approval"},
]
NON_LEVEL_POLICY = [{"type": "administrative_approval"}]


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


def _make_template(session, tenant="tenant-a", body=CERT_BODY, version_number=1):
    templates = SqlAlchemyTemplateRepository(session, tenant_id=tenant)
    template = Template.create(tenant_id=tenant, code="certificate", name="Certificate")
    templates.add(template)
    versions = SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant)
    definitions = SqlAlchemyTemplateDefinitionRepository(session, tenant_id=tenant)
    version = TemplateVersion.create(tenant_id=tenant, template_id=template.id, number=version_number)
    definition = TemplateDefinition.create(
        tenant_id=tenant, version_id=version.id,
        body_html=body,
        allowed_schema=CERT_SCHEMA,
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


def _seed_school(session, tenant="tenant-a"):
    from app.models.school import School

    if session.get(School, tenant) is None:
        session.add(
            School(
                id=tenant, name="School", code=f"SCH-{tenant[-1]}", email=f"{tenant}@x.com",
                language="en", timezone="UTC", currency="DZD", subscription_plan="FREE",
                is_active=True,
            )
        )
        session.commit()


def _seed_student(session, tenant="tenant-a", student_id=None, code=None):
    from app.models.student import Student

    student_id = student_id or f"stu-{tenant[-1]}"
    code = code or f"STU-{tenant[-1]}"
    if session.get(Student, student_id) is None:
        session.add(
            Student(
                id=student_id, school_id=tenant, student_code=code,
                first_name="Ann", last_name="Applicant", gender="FEMALE",
            )
        )
        session.commit()


def _seed_enrollment(session, tenant="tenant-a", student_id=None, level_id="lvl-1",
                     status="completed"):
    from app.models.enrollment import Enrollment

    student_id = student_id or f"stu-{tenant[-1]}"
    enrollment_id = f"enr-{tenant[-1]}-{student_id}-{level_id}"
    existing = session.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
    if existing is not None:
        session.delete(existing)
        session.commit()
    session.add(
        Enrollment(
            id=enrollment_id, school_id=tenant, tenant_id=tenant, version=1,
            student_id=student_id, subject_id="s", program_id="p", level_id=level_id,
            level_code="L1", level_name="Level 1", status=status,
        )
    )
    session.commit()


def _seed_level(session, tenant="tenant-a", level_id="lvl-1"):
    # Level is validated via the level repository — seed a Level row.
    from app.models.level import Level

    if session.query(Level).filter(Level.id == level_id).first() is None:
        session.add(
            Level(
                id=level_id, school_id=tenant, tenant_id=tenant, version=1,
                code="L1", name="Level 1",
            )
        )
        session.commit()


def _setup(session, storage, tenant="tenant-a", numbering_enabled=False,
           prefix="CERT-", eligible=("lvl-1",), policy=LEVEL_POLICY):
    _seed_school(session, tenant)
    _seed_student(session, tenant)
    _seed_enrollment(session, tenant)
    template_id, version = _make_template(session, tenant)
    policy_result = CreatePolicyHandler(
        SqlAlchemyCompletionPolicyRepository(session, tenant_id=tenant),
        SessionUnitOfWork(session),
    ).handle(
        CreatePolicyCommand(
            tenant_id=tenant, code="level-completion", name="Level Completion",
            criteria=policy,
        )
    )
    assert policy_result.is_success
    config_result = ConfigureCertificatesHandler(
        SqlAlchemyCertificateConfigRepository(session, tenant_id=tenant),
        SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant),
        SqlAlchemyCompletionPolicyRepository(session, tenant_id=tenant),
        SessionUnitOfWork(session),
    ).handle(
        ConfigureCertificatesCommand(
            tenant_id=tenant,
            template_id=template_id,
            template_version=version,
            numbering_enabled=numbering_enabled,
            numbering_prefix=prefix,
            eligible_level_ids=list(eligible),
            active_policy_id=policy_result.unwrap().id,
        )
    )
    assert config_result.is_success
    return template_id, version, policy_result.unwrap().id


def _draft_handler(session, storage, tenant="tenant-a"):
    return CreateCertificateDraftHandler(
        SqlAlchemyCertificateConfigRepository(session, tenant_id=tenant),
        SqlAlchemyCompletionPolicyRepository(session, tenant_id=tenant),
        SqlAlchemyCertificateRepository(session, tenant_id=tenant),
        SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant),
        SqlAlchemyTemplateDefinitionRepository(session, tenant_id=tenant),
        SqlAlchemyOfficialDocumentRepository(session, tenant_id=tenant),
        SqlAlchemyOfficialDocumentSnapshotRepository(session, tenant_id=tenant),
        SqlAlchemyGenerationRequestRepository(session, tenant_id=tenant),
        SqlAlchemyDocumentAuditRepository(session, tenant_id=tenant),
        SqlAlchemyCertificateAuditRepository(session, tenant_id=tenant),
        storage,
        SessionUnitOfWork(session),
        session,
    )


def _create_draft(session, storage, tenant="tenant-a", context_type="LEVEL_COMPLETION",
                  context_ref="lvl-1", student_id=None, approval=True):
    if student_id is None:
        student_id = f"stu-{tenant[-1]}"
    return _draft_handler(session, storage, tenant).handle(
        CreateCertificateDraftCommand(
            tenant_id=tenant,
            achievement_context_type=context_type,
            context_ref=context_ref,
            student_id=student_id,
            administrative_approval=approval,
            created_by="issuer-1",
        )
    )


def _issue(session, certificate_id, tenant="tenant-a"):
    return IssueCertificateHandler(
        SqlAlchemyCertificateRepository(session, tenant_id=tenant),
        SqlAlchemyCertificateAuditRepository(session, tenant_id=tenant),
        SessionUnitOfWork(session),
    ).handle(
        IssueCertificateCommand(tenant_id=tenant, certificate_id=certificate_id, issued_by="issuer-1")
    )


class TestCompletionPolicyConfiguration:
    def test_policy_creation_and_schema_validation(self, session):
        handler = CreatePolicyHandler(
            SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        )
        ok = handler.handle(
            CreatePolicyCommand(tenant_id="tenant-a", code="p1", name="P1", criteria=LEVEL_POLICY)
        )
        assert ok.is_success
        assert ok.unwrap().version == 1
        # unknown criterion types are rejected — no arbitrary rules (Q5)
        bad = handler.handle(
            CreatePolicyCommand(
                tenant_id="tenant-a", code="p2", name="P2",
                criteria=[{"type": "attendance_percentage", "min": 80}],
            )
        )
        assert bad.is_failure
        assert bad.error_or_none().code == "VALIDATION"
        dup = handler.handle(
            CreatePolicyCommand(tenant_id="tenant-a", code="p1", name="P1-bis", criteria=LEVEL_POLICY)
        )
        assert dup.is_failure
        assert dup.error_or_none().code == "CONFLICT"

    def test_level_eligibility_configuration(self, session):
        _seed_school(session)
        template_id, version = _make_template(session)
        policy_result = CreatePolicyHandler(
            SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            CreatePolicyCommand(
                tenant_id="tenant-a", code="pc", name="PC", criteria=LEVEL_POLICY,
            )
        )
        config_result = ConfigureCertificatesHandler(
            SqlAlchemyCertificateConfigRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            ConfigureCertificatesCommand(
                tenant_id="tenant-a",
                template_id=template_id, template_version=version,
                eligible_level_ids=["lvl-1", "lvl-3"],
                active_policy_id=policy_result.unwrap().id,
            )
        )
        assert config_result.is_success
        config = config_result.unwrap()
        assert config.eligible_levels() == ["lvl-1", "lvl-3"]
        # re-configure (E: school chooses which levels are eligible)
        updated = ConfigureCertificatesHandler(
            SqlAlchemyCertificateConfigRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            ConfigureCertificatesCommand(
                tenant_id="tenant-a",
                template_id=template_id, template_version=version,
                eligible_level_ids=["lvl-2"],
                active_policy_id=policy_result.unwrap().id,
            )
        )
        assert updated.is_success
        assert updated.unwrap().eligible_levels() == ["lvl-2"]
        assert updated.unwrap().version == 2


class TestEligibilityEvaluation:
    def test_eligible_level_completion(self, session, storage):
        _setup(session, storage)
        result = EvaluateEligibilityHandler(
            SqlAlchemyCertificateConfigRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
        ).handle(
            EvaluateEligibilityCommand(
                tenant_id="tenant-a", achievement_context_type="LEVEL_COMPLETION",
                context_ref="lvl-1", student_id="stu-a", administrative_approval=True,
            ),
            session,
        )
        assert result.is_success
        assert result.unwrap().eligible is True

    def test_ineligible_enrollment_status(self, session, storage):
        _setup(session, storage)
        _seed_enrollment(session, level_id="lvl-1", status="active")  # not completed
        result = EvaluateEligibilityHandler(
            SqlAlchemyCertificateConfigRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
        ).handle(
            EvaluateEligibilityCommand(
                tenant_id="tenant-a", achievement_context_type="LEVEL_COMPLETION",
                context_ref="lvl-1", student_id="stu-a", administrative_approval=True,
            ),
            session,
        )
        assert result.is_success
        assert result.unwrap().eligible is False

    def test_ineligible_level_not_eligible(self, session, storage):
        _setup(session, storage, eligible=("lvl-2",))
        _seed_enrollment(session, level_id="lvl-1", status="completed")
        result = EvaluateEligibilityHandler(
            SqlAlchemyCertificateConfigRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
        ).handle(
            EvaluateEligibilityCommand(
                tenant_id="tenant-a", achievement_context_type="LEVEL_COMPLETION",
                context_ref="lvl-1", student_id="stu-a", administrative_approval=True,
            ),
            session,
        )
        assert result.is_success
        assert result.unwrap().eligible is False

    def test_ineligible_without_administrative_approval(self, session, storage):
        _setup(session, storage)
        result = EvaluateEligibilityHandler(
            SqlAlchemyCertificateConfigRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
        ).handle(
            EvaluateEligibilityCommand(
                tenant_id="tenant-a", achievement_context_type="LEVEL_COMPLETION",
                context_ref="lvl-1", student_id="stu-a", administrative_approval=False,
            ),
            session,
        )
        assert result.is_success
        assert result.unwrap().eligible is False

    def test_course_workshop_training_contexts(self, session, storage):
        # Q7: course/workshop/training certificates are independent of Level
        _setup(session, storage, policy=NON_LEVEL_POLICY)
        for context in ("COURSE_COMPLETION", "WORKSHOP_COMPLETION", "TRAINING_COMPLETION"):
            eligible = EvaluateEligibilityHandler(
                SqlAlchemyCertificateConfigRepository(session, tenant_id="tenant-a"),
                SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
            ).handle(
                EvaluateEligibilityCommand(
                    tenant_id="tenant-a", achievement_context_type=context,
                    context_ref=f"ref-{context.lower()}", student_id=None,
                    administrative_approval=True,
                ),
                session,
            )
            assert eligible.is_success
            assert eligible.unwrap().eligible is True
            ineligible = EvaluateEligibilityHandler(
                SqlAlchemyCertificateConfigRepository(session, tenant_id="tenant-a"),
                SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
            ).handle(
                EvaluateEligibilityCommand(
                    tenant_id="tenant-a", achievement_context_type=context,
                    context_ref=f"ref-{context.lower()}", student_id=None,
                    administrative_approval=False,
                ),
                session,
            )
            assert ineligible.is_success
            assert ineligible.unwrap().eligible is False


class TestIssuance:
    def test_level_certificate_issue_lifecycle(self, session, storage):
        template_id, version, policy_id = _setup(session, storage)
        result = _create_draft(session, storage)
        assert result.is_success
        cert = result.unwrap()
        assert cert.lifecycle == "DRAFT"
        assert cert.achievement_context_type == "LEVEL_COMPLETION"
        assert cert.context_ref == "lvl-1"
        assert cert.student_id == "stu-a"
        assert cert.official_document_id is not None
        assert cert.snapshot_id is not None
        # draft cannot be downloaded (K: lifecycle)
        download = DownloadCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
            SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a"),
            SqlAlchemyDocumentAuditRepository(session, tenant_id="tenant-a"),
            storage, SessionUnitOfWork(session),
        ).handle(
            DownloadCertificateCommand(tenant_id="tenant-a", certificate_id=cert.id)
        )
        assert download.is_failure
        assert download.error_or_none().code == "CONFLICT"
        # DRAFT -> ISSUED
        issued = _issue(session, cert.id)
        assert issued.is_success
        assert issued.unwrap().lifecycle == "ISSUED"
        assert issued.unwrap().issued_at is not None
        # issuing twice is a lifecycle conflict
        again = _issue(session, cert.id)
        assert again.is_failure
        assert again.error_or_none().code == "CONFLICT"

    def test_course_workshop_training_certificates(self, session, storage):
        _setup(session, storage, policy=NON_LEVEL_POLICY)
        for context in ("COURSE_COMPLETION", "WORKSHOP_COMPLETION", "TRAINING_COMPLETION"):
            result = _create_draft(
                session, storage, context_type=context,
                context_ref=f"ref-{context.lower()}", student_id=None,
            )
            assert result.is_success, context
            cert = result.unwrap()
            assert cert.lifecycle == "DRAFT"
            assert cert.context_ref == f"ref-{context.lower()}"
            issued = _issue(session, cert.id)
            assert issued.is_success, context

    def test_issue_ineligible_fails(self, session, storage):
        _setup(session, storage)
        result = _create_draft(session, storage, approval=False)
        assert result.is_failure
        assert result.error_or_none().code == "NOT_ELIGIBLE"

    def test_duplicate_identity_conflict(self, session, storage):
        _setup(session, storage)
        handler = _draft_handler(session, storage)
        first = handler.handle(
            CreateCertificateDraftCommand(
                tenant_id="tenant-a", achievement_context_type="LEVEL_COMPLETION",
                context_ref="lvl-1", student_id="stu-a", administrative_approval=True,
                idempotency_key="key-1", created_by="issuer-1",
            )
        )
        assert first.is_success
        # a DIFFERENT issuance operation for the same identity must conflict —
        # never two certificates accidentally (X)
        second = handler.handle(
            CreateCertificateDraftCommand(
                tenant_id="tenant-a", achievement_context_type="LEVEL_COMPLETION",
                context_ref="lvl-1", student_id="stu-a", administrative_approval=True,
                idempotency_key="key-2", created_by="issuer-1",
            )
        )
        assert second.is_failure
        assert second.error_or_none().code == "CONFLICT"

    def test_idempotency_duplicate_request_returns_same(self, session, storage):
        _setup(session, storage)
        handler = _draft_handler(session, storage)
        command = CreateCertificateDraftCommand(
            tenant_id="tenant-a", achievement_context_type="LEVEL_COMPLETION",
            context_ref="lvl-1", student_id="stu-a", administrative_approval=True,
            idempotency_key="idem-1", created_by="issuer-1",
        )
        first = handler.handle(command)
        assert first.is_success
        # same idempotency key (e.g. network retry) → same certificate
        second = handler.handle(command)
        assert second.is_success
        assert second.unwrap().id == first.unwrap().id

    def test_tenant_isolation(self, session, storage):
        _setup(session, storage, tenant="tenant-a")
        _setup(session, storage, tenant="tenant-b", eligible=("lvl-1",))
        a = _create_draft(session, storage, tenant="tenant-a")
        b = _create_draft(session, storage, tenant="tenant-b")
        assert a.is_success and b.is_success
        # cross-tenant read → NOT_FOUND
        cross = GetCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
        ).handle("tenant-a", b.unwrap().id)
        assert cross.is_failure
        assert cross.error_or_none().code == "NOT_FOUND"


class TestRevokeAndReissue:
    def test_revoke_preserves_original(self, session, storage):
        _setup(session, storage)
        created = _create_draft(session, storage)
        cert = created.unwrap()
        _issue(session, cert.id)
        revoked = RevokeCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCertificateAuditRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            RevokeCertificateCommand(tenant_id="tenant-a", certificate_id=cert.id, revoked_by="issuer-1")
        )
        assert revoked.is_success
        assert revoked.unwrap().lifecycle == "REVOKED"
        assert revoked.unwrap().revoked_at is not None
        # the record still exists; the number is preserved
        fetched = GetCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
        ).handle("tenant-a", cert.id)
        assert fetched.is_success
        # revoking a revoked certificate is a conflict
        again = RevokeCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCertificateAuditRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            RevokeCertificateCommand(tenant_id="tenant-a", certificate_id=cert.id)
        )
        assert again.is_failure

    def test_reissue_creates_new_identity_original_preserved(self, session, storage):
        _setup(session, storage)
        created = _create_draft(session, storage)
        original = created.unwrap()
        _issue(session, original.id)
        # capture the original artifact before reissue
        documents = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a")
        original_doc = documents.get_by_id(original.official_document_id)
        original_artifact = storage.retrieve(
            "tenant-a", StorageKey.parse(original_doc.artifact_storage_key),
        )
        replacement = ReissueCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCertificateAuditRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
            _draft_handler(session, storage),
        ).handle(
            ReissueCertificateCommand(tenant_id="tenant-a", certificate_id=original.id, created_by="issuer-1")
        )
        assert replacement.is_success
        new_cert = replacement.unwrap()
        assert new_cert.id != original.id
        assert new_cert.reissued_from_id == original.id
        # the original is now REVOKED (superseded) — never deleted
        original_after = GetCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
        ).handle("tenant-a", original.id)
        assert original_after.is_success
        assert original_after.unwrap().lifecycle == "REVOKED"
        assert original_after.unwrap().reissued_to_id == new_cert.id
        # original artifact is byte-identical and still downloadable
        original_doc_after = documents.get_by_id(original.official_document_id)
        artifact_after = storage.retrieve(
            "tenant-a", StorageKey.parse(original_doc_after.artifact_storage_key),
        )
        assert artifact_after == original_artifact
        # the replacement is a fresh DRAFT of the same context
        assert new_cert.lifecycle == "DRAFT"
        assert new_cert.achievement_context_type == "LEVEL_COMPLETION"


class TestNumbering:
    def test_numbering_disabled(self, session, storage):
        _setup(session, storage, numbering_enabled=False)
        result = _create_draft(session, storage)
        assert result.is_success
        assert result.unwrap().certificate_number is None

    def test_numbering_enabled_controlled_sequence(self, session, storage):
        _setup(session, storage, numbering_enabled=True, prefix="CERT-")
        a = _create_draft(session, storage)
        assert a.is_success
        assert a.unwrap().certificate_number == "CERT-000001"
        # revoke then reissue — the sequence continues and is never reused
        _issue(session, a.unwrap().id)
        replacement = ReissueCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCertificateAuditRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
            _draft_handler(session, storage),
        ).handle(
            ReissueCertificateCommand(tenant_id="tenant-a", certificate_id=a.unwrap().id, created_by="issuer-1")
        )
        assert replacement.is_success
        assert replacement.unwrap().certificate_number == "CERT-000002"
        # the revoked original keeps its number (historically preserved)
        original = GetCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
        ).handle("tenant-a", a.unwrap().id)
        assert original.unwrap().certificate_number == "CERT-000001"


class TestHistoricalReproducibility:
    def test_template_v1_v2_reproducibility(self, session, storage):
        """P-R: Certificate A (V1) stays byte-identical + V1-associated
        after the template is updated and Certificate B (V2) is issued."""
        template_id, version, policy_id = _setup(session, storage)
        a = _create_draft(session, storage)
        assert a.is_success
        cert_a = a.unwrap()
        _issue(session, cert_a.id)
        documents = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a")
        snapshots = SqlAlchemyOfficialDocumentSnapshotRepository(session, tenant_id="tenant-a")
        doc_a = documents.get_by_id(cert_a.official_document_id)
        snapshot_a = snapshots.get_by_document("tenant-a", cert_a.official_document_id)
        assert snapshot_a is not None
        assert snapshot_a.template_version == 1
        artifact_a = storage.retrieve("tenant-a", StorageKey.parse(doc_a.artifact_storage_key))

        # template V2 (substantive change → new version, ADR-044 Q10-Q12)
        versions = SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a")
        definitions = SqlAlchemyTemplateDefinitionRepository(session, tenant_id="tenant-a")
        number = versions.next_number(template_id)
        version_b = TemplateVersion.create(tenant_id="tenant-a", template_id=template_id, number=number)
        definition_b = TemplateDefinition.create(
            tenant_id="tenant-a", version_id=version_b.id,
            body_html=CERT_BODY + "<p>V2</p>",
            allowed_schema=CERT_SCHEMA, bindings={},
            output_capabilities=["html"], asset_refs=[],
            localization_variants=LOCALES,
        )
        versions.add(version_b)
        definitions.add(definition_b)
        session.commit()
        version_b = versions.get_by_number(template_id, number)
        version_b.attach_definition(definition_b.id)
        version_b.publish()
        versions.update(version_b)
        session.commit()

        # the school re-points its certificate configuration to V2 —
        # current configuration changes never reinterpret Certificate A
        from app.application.document_engine.certificate_handlers import (
            ConfigureCertificatesCommand,
            ConfigureCertificatesHandler,
        )
        config_update = ConfigureCertificatesHandler(
            SqlAlchemyCertificateConfigRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCompletionPolicyRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            ConfigureCertificatesCommand(
                tenant_id="tenant-a",
                template_id=template_id,
                template_version=number,
                numbering_enabled=False,
                eligible_level_ids=["lvl-1"],
                active_policy_id=policy_id,
            )
        )
        assert config_update.is_success

        # revoke A, then reissue → B (V2)
        RevokeCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCertificateAuditRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(RevokeCertificateCommand(tenant_id="tenant-a", certificate_id=cert_a.id, revoked_by="issuer-1"))
        replacement = ReissueCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
            SqlAlchemyCertificateAuditRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
            _draft_handler(session, storage),
        ).handle(
            ReissueCertificateCommand(tenant_id="tenant-a", certificate_id=cert_a.id, created_by="issuer-1")
        )
        assert replacement.is_success
        cert_b = replacement.unwrap()
        snapshot_b = snapshots.get_by_document("tenant-a", cert_b.official_document_id)
        assert snapshot_b is not None
        assert snapshot_b.template_version == 2

        # A: byte-identical + still V1-associated after DB reload
        session.expire_all()
        doc_a_after = documents.get_by_id(cert_a.official_document_id)
        snapshot_a_after = snapshots.get_by_document("tenant-a", cert_a.official_document_id)
        artifact_a_after = storage.retrieve("tenant-a", StorageKey.parse(doc_a_after.artifact_storage_key))
        assert artifact_a_after == artifact_a
        assert snapshot_a_after.template_version == 1
        assert snapshot_a_after.template_definition == snapshot_a.template_definition
        assert snapshot_b.template_version == 2
        assert "V2" in snapshot_b.template_definition
        assert "V2" not in snapshot_a_after.template_definition

    def test_snapshot_captures_policy_and_eligibility(self, session, storage):
        _setup(session, storage)
        result = _create_draft(session, storage)
        cert = result.unwrap()
        snapshot = SqlAlchemyOfficialDocumentSnapshotRepository(
            session, tenant_id="tenant-a",
        ).get_by_document("tenant-a", cert.official_document_id)
        assert snapshot is not None
        source_context = json.loads(snapshot.source_context)
        assert source_context["policy_id"] == cert.policy_id
        assert source_context["eligible_level_ids"] == ["lvl-1"]
        assert json.loads(cert.policy_snapshot)["criteria"] == LEVEL_POLICY
        evaluation = json.loads(cert.eligibility_evaluation)
        assert evaluation["eligible"] is True
        assert len(evaluation["criteria_results"]) == 3


class TestDownloadAndAudit:
    def test_download_issued_certificate(self, session, storage):
        _setup(session, storage)
        created = _create_draft(session, storage)
        cert = created.unwrap()
        _issue(session, cert.id)
        result = DownloadCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-a"),
            SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a"),
            SqlAlchemyDocumentAuditRepository(session, tenant_id="tenant-a"),
            storage, SessionUnitOfWork(session),
        ).handle(
            DownloadCertificateCommand(tenant_id="tenant-a", certificate_id=cert.id, downloaded_by="issuer-1")
        )
        assert result.is_success
        artifact, mime, filename = result.unwrap()
        assert b"Certificate" in artifact
        assert mime == "text/html"
        # download is audited
        events = SqlAlchemyCertificateAuditRepository(
            session, tenant_id="tenant-a",
        ).list_by_certificate("tenant-a", cert.id)
        document_events = SqlAlchemyDocumentAuditRepository(
            session, tenant_id="tenant-a",
        ).list_by_document("tenant-a", cert.official_document_id)
        assert [e.event for e in document_events if "download" in e.event] == ["certificate.downloaded"]
        assert [e.event for e in events] == ["certificate.created", "certificate.issued"]
        # audit events carry no payloads
        for event in events:
            assert event.details is not None
            assert "student_name" not in event.details

    def test_cross_tenant_download_blocked(self, session, storage):
        _setup(session, storage, tenant="tenant-a")
        _setup(session, storage, tenant="tenant-b")
        a = _create_draft(session, storage, tenant="tenant-a").unwrap()
        _issue(session, a.id, tenant="tenant-a")
        result = DownloadCertificateHandler(
            SqlAlchemyCertificateRepository(session, tenant_id="tenant-b"),
            SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-b"),
            SqlAlchemyDocumentAuditRepository(session, tenant_id="tenant-b"),
            storage, SessionUnitOfWork(session),
        ).handle(
            DownloadCertificateCommand(tenant_id="tenant-b", certificate_id=a.id)
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
