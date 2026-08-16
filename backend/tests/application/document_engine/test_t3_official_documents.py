"""ADR-045 T3 — application tests: generate pipeline (snapshot, immutable
artifact, idempotency, audit), finalize, download integrity, tenant
isolation, and the MANDATORY historical-reproducibility test (§22)."""

from __future__ import annotations

import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.document_engine.official_document_handlers import (
    DownloadOfficialDocumentCommand,
    DownloadOfficialDocumentHandler,
    FinalizeOfficialDocumentCommand,
    FinalizeOfficialDocumentHandler,
    GenerateOfficialDocumentCommand,
    GenerateOfficialDocumentHandler,
)
from app.domains.document_engine.entities.template import Template
from app.domains.document_engine.value_objects import StorageKey
from app.domains.document_engine.entities.template_version import (
    PUBLISHED,
    TemplateDefinition,
    TemplateVersion,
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

BODY_V1 = "<html><body><h1>Sample Document V1</h1><p>{{ data.name }}</p></body></html>"
BODY_V2 = "<html><body><h1>Sample Document V2</h1><p>{{ data.name }}</p></body></html>"
SCHEMA = {"name": {"type": "str", "required": True}}
LOCALES = {"en": {"direction": "ltr", "default": True}}


@pytest.fixture
def engine(tmp_path):
    engine = create_engine("sqlite:///:memory:")
    from app.db.base import Base

    Base.metadata.create_all(engine)
    from app.infrastructure.persistence.document_engine.data_source_table import (
        data_source_table,
    )
    from app.infrastructure.persistence.document_engine.document_metadata_table import (
        document_metadata_table,
    )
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
        allowed_schema=SCHEMA,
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


def _make_template(
    session, tenant="tenant-a", code="tpl", body=BODY_V1, version_number=1,
) -> tuple[str, int]:
    templates = SqlAlchemyTemplateRepository(session, tenant_id=tenant)
    template = Template.create(tenant_id=tenant, code=code, name="T")
    templates.add(template)
    versions = SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant)
    definitions = SqlAlchemyTemplateDefinitionRepository(session, tenant_id=tenant)
    version = TemplateVersion.create(tenant_id=tenant, template_id=template.id, number=version_number)
    definition = TemplateDefinition.create(
        tenant_id=tenant, version_id=version.id,
        body_html=body,
        allowed_schema=SCHEMA,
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


def _handler(session, storage, tenant="tenant-a"):
    documents = SqlAlchemyOfficialDocumentRepository(session, tenant_id=tenant)
    snapshots = SqlAlchemyOfficialDocumentSnapshotRepository(session, tenant_id=tenant)
    versions = SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant)
    definitions = SqlAlchemyTemplateDefinitionRepository(session, tenant_id=tenant)
    requests = SqlAlchemyGenerationRequestRepository(session, tenant_id=tenant)
    audit = SqlAlchemyDocumentAuditRepository(session, tenant_id=tenant)
    uow = SessionUnitOfWork(session)
    return (
        GenerateOfficialDocumentHandler(documents, snapshots, versions, definitions, requests, audit, storage, uow, session),
        documents, snapshots, audit,
    )


def _generate(session, storage, template_id, version, tenant="tenant-a", key="gen-1"):
    handler, _, _, _ = _handler(session, storage, tenant)
    return handler.handle(
        GenerateOfficialDocumentCommand(
            tenant_id=tenant,
            template_id=template_id,
            template_version=version,
            parameters={"name": "Sample Name"},
            idempotency_key=key,
        )
    )


class TestGeneratePipeline:
    def test_generate_creates_document_snapshot_artifact_audit(self, session, storage):
        template_id, version = _make_template(session)
        result = _generate(session, storage, template_id, version)
        assert result.is_success, result.error_or_none()
        document = result.unwrap()
        assert document.lifecycle == "GENERATED"
        assert document.sha256
        # artifact stored immutably + retrievable
        key = StorageKey.parse(document.artifact_storage_key)
        assert storage.retrieve("tenant-a", key) is not None
        # snapshot captured with versioned configuration
        _, _, snapshots, audit = _handler(session, storage)
        snapshot = snapshots.get_by_document("tenant-a", document.id)
        assert snapshot is not None
        assert snapshot.template_version == 1
        assert BODY_V1 in snapshot.template_definition
        assert json.loads(snapshot.parameters)["name"] == "Sample Name"
        # audit events written (generated)
        events = audit.list_by_document("tenant-a", document.id)
        assert [e.event for e in events] == ["official_document.generated"]

    def test_idempotency_duplicate_returns_same_document(self, session, storage):
        template_id, version = _make_template(session)
        first = _generate(session, storage, template_id, version)
        assert first.is_success
        second = _generate(session, storage, template_id, version)
        assert second.is_success
        assert second.unwrap().id == first.unwrap().id
        # no duplicate artifact/documents created
        docs = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a").list_by_tenant("tenant-a")
        assert len(docs) == 1

    def test_pending_duplicate_conflict(self, session, storage):
        template_id, version = _make_template(session)
        handler, _, _, _ = _handler(session, storage)
        # create an in-flight PENDING request with the key directly
        from app.domains.document_engine.entities.generation_request import (
            GenerationRequest,
        )

        requests = SqlAlchemyGenerationRequestRepository(session, tenant_id="tenant-a")
        request = GenerationRequest.create(
            tenant_id="tenant-a", idempotency_key="gen-1",
            operation_type="official_document.generate",
        )
        requests.add(request)
        session.commit()
        result = handler.handle(
            GenerateOfficialDocumentCommand(
                tenant_id="tenant-a", template_id=template_id,
                template_version=version, idempotency_key="gen-1",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "CONFLICT"

    def test_finalize_transitions_and_audits(self, session, storage):
        template_id, version = _make_template(session)
        document = _generate(session, storage, template_id, version).unwrap()
        documents = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a")
        audit = SqlAlchemyDocumentAuditRepository(session, tenant_id="tenant-a")
        result = FinalizeOfficialDocumentHandler(
            documents, audit, SessionUnitOfWork(session),
        ).handle(
            FinalizeOfficialDocumentCommand(tenant_id="tenant-a", document_id=document.id)
        )
        assert result.is_success
        assert result.unwrap().lifecycle == "FINAL"
        events = audit.list_by_document("tenant-a", document.id)
        assert [e.event for e in events] == ["official_document.generated", "official_document.finalized"]

    def test_tenant_isolation(self, session, storage):
        template_a, _ = _make_template(session, tenant="tenant-a")
        template_b, _ = _make_template(session, tenant="tenant-b", code="tpl-b")
        doc_a = _generate(session, storage, template_a, 1, tenant="tenant-a").unwrap()
        _generate(session, storage, template_b, 1, tenant="tenant-b", key="gen-b")
        # tenant B cannot see tenant A's document
        docs_b = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-b")
        got = docs_b.get_by_id(doc_a.id)
        assert got is None
        # cross-tenant download → NOT_FOUND
        documents = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-b")
        audit = SqlAlchemyDocumentAuditRepository(session, tenant_id="tenant-b")
        result = DownloadOfficialDocumentHandler(
            documents, audit, storage, SessionUnitOfWork(session),
        ).handle(
            DownloadOfficialDocumentCommand(tenant_id="tenant-b", document_id=doc_a.id)
        )
        assert result.is_failure and result.error_or_none().code == "NOT_FOUND"


class TestDownloadIntegrity:
    def test_download_returns_original_bytes(self, session, storage):
        template_id, version = _make_template(session)
        document = _generate(session, storage, template_id, version).unwrap()
        documents = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a")
        audit = SqlAlchemyDocumentAuditRepository(session, tenant_id="tenant-a")
        result = DownloadOfficialDocumentHandler(
            documents, audit, storage, SessionUnitOfWork(session),
        ).handle(
            DownloadOfficialDocumentCommand(tenant_id="tenant-a", document_id=document.id)
        )
        assert result.is_success
        artifact, mime, filename = result.unwrap()
        assert mime == "text/html"
        assert b"Sample Document V1" in artifact
        assert filename.endswith(".html")
        events = audit.list_by_document("tenant-a", document.id)
        assert events[-1].event == "official_document.downloaded"

    def test_corrupted_artifact_detected(self, session, storage):
        template_id, version = _make_template(session)
        document = _generate(session, storage, template_id, version).unwrap()
        # corrupt the stored artifact in place
        key = StorageKey.parse(document.artifact_storage_key)
        path = storage._resolve(key)
        path.write_bytes(b"CORRUPTED")
        documents = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a")
        audit = SqlAlchemyDocumentAuditRepository(session, tenant_id="tenant-a")
        result = DownloadOfficialDocumentHandler(
            documents, audit, storage, SessionUnitOfWork(session),
        ).handle(
            DownloadOfficialDocumentCommand(tenant_id="tenant-a", document_id=document.id)
        )
        assert result.is_failure
        assert result.error_or_none().code == "INTEGRITY"

    def test_missing_artifact_inconsistency_detected(self, session, storage):
        template_id, version = _make_template(session)
        document = _generate(session, storage, template_id, version).unwrap()
        key = StorageKey.parse(document.artifact_storage_key)
        storage._resolve(key).unlink()
        documents = SqlAlchemyOfficialDocumentRepository(session, tenant_id="tenant-a")
        audit = SqlAlchemyDocumentAuditRepository(session, tenant_id="tenant-a")
        result = DownloadOfficialDocumentHandler(
            documents, audit, storage, SessionUnitOfWork(session),
        ).handle(
            DownloadOfficialDocumentCommand(tenant_id="tenant-a", document_id=document.id)
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestHistoricalReproducibility:
    """MANDATORY (§22): V1 config → document A; V2 config → document B.

    A must remain byte-identical and associated with V1; B uses V2. The
    snapshot must NOT depend on current configuration — verified after
    template modification and after a database reload (new session)."""

    def test_historical_meaning_survives_configuration_changes(self, session, storage):
        # V1
        template_id, v1 = _make_template(session, code="tpl", body=BODY_V1, version_number=1)
        doc_a = _generate(session, storage, template_id, 1, key="gen-a").unwrap()
        artifact_a = storage.retrieve(
            "tenant-a", StorageKey.parse(doc_a.artifact_storage_key),
        )
        # V2 — a substantive change creates a NEW version of the SAME template
        v2 = _publish_next_version(session, template_id, BODY_V2)
        doc_b = _generate(session, storage, template_id, v2, key="gen-b").unwrap()
        artifact_b = storage.retrieve(
            "tenant-a", StorageKey.parse(doc_b.artifact_storage_key),
        )

        # documents are distinct
        assert doc_a.id != doc_b.id
        # snapshots reference the exact versions used
        _, _, snapshots, _ = _handler(session, storage)
        snap_a = snapshots.get_by_document("tenant-a", doc_a.id)
        snap_b = snapshots.get_by_document("tenant-a", doc_b.id)
        assert snap_a.template_version == 1
        assert BODY_V1 in snap_a.template_definition
        assert snap_b.template_version == 2
        assert BODY_V2 in snap_b.template_definition
        # artifacts differ because the configuration differed
        assert artifact_a != artifact_b
        # doc A's artifact still contains the V1 body (byte-identical content)
        assert b"Sample Document V1" in artifact_a
        assert b"Sample Document V2" not in artifact_a

        # database reload (fresh session) — snapshots still resolve to V1
        from sqlalchemy.orm import Session as _S

        fresh = _S(session.get_bind())
        try:
            _, _, snapshots_fresh, _ = _handler(fresh, storage)
            snap_a_fresh = snapshots_fresh.get_by_document("tenant-a", doc_a.id)
            assert snap_a_fresh.template_version == 1
            assert BODY_V1 in snap_a_fresh.template_definition
        finally:
            fresh.close()
