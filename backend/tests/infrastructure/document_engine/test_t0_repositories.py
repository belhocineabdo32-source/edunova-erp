"""ADR-045 T0 — tenant-scoped repository tests for the foundation tables."""

from __future__ import annotations

import pytest

from app.domains.document_engine.entities.data_source_definition import (
    DataSourceDefinition,
)
from app.domains.document_engine.entities.document_metadata import (
    DocumentMetadata,
)
from app.domains.document_engine.entities.generation_request import (
    COMPLETED,
    GenerationRequest,
)
from app.domains.document_engine.value_objects import (
    IdempotencyKey,
    Sha256Hex,
    StorageKey,
)
from app.infrastructure.persistence.document_engine import (
    SqlAlchemyDataSourceRepository,
    SqlAlchemyDocumentMetadataRepository,
    SqlAlchemyGenerationRequestRepository,
)


def _metadata(tenant="tenant-a", doc_id="doc-1"):
    return DocumentMetadata.create(
        tenant_id=tenant,
        document_type="official_document",
        storage_key=StorageKey(tenant, 2026, "official_document", doc_id),
        sha256=Sha256Hex("a" * 64),
        mime="application/pdf",
        size=10,
    )


def _definition(tenant="tenant-a", code="src"):
    return DataSourceDefinition.create(
        tenant_id=tenant,
        source_code=code,
        result_schema={"f": {"type": "str"}},
        parameters=[],
        required_capability="report.view",
        retrieval_ref="svc.f",
    )


def _request(tenant="tenant-a", key="k-1"):
    return GenerationRequest.create(
        tenant_id=tenant,
        idempotency_key=key,
        operation_type="document.generate",
    )


class TestDocumentMetadataRepository:
    def test_add_get_list(self, session) -> None:
        repo = SqlAlchemyDocumentMetadataRepository(session, tenant_id="tenant-a")
        m = _metadata()
        repo.add(m)
        session.commit()
        loaded = repo.get_by_id(m.id)
        assert loaded is not None
        assert loaded.storage_key.value == "tenant-a/2026/official_document/doc-1"
        assert loaded.sha256.value == "a" * 64
        assert loaded.immutable is True
        assert [x.id for x in repo.list_by_tenant("tenant-a")] == [m.id]
        assert repo.get_by_storage_key("tenant-a", m.storage_key.value) is not None

    def test_tenant_isolation(self, session) -> None:
        repo_a = SqlAlchemyDocumentMetadataRepository(session, tenant_id="tenant-a")
        repo_b = SqlAlchemyDocumentMetadataRepository(session, tenant_id="tenant-b")
        m = _metadata(tenant="tenant-a")
        repo_a.add(m)
        session.commit()
        # tenant B cannot see tenant A's record (invalid tenant access)
        assert repo_b.get_by_id(m.id) is None
        assert repo_b.get_by_storage_key("tenant-a", m.storage_key.value) is None
        assert repo_b.list_by_tenant("tenant-b") == []

    def test_unscoped_write_refused(self, session) -> None:
        repo = SqlAlchemyDocumentMetadataRepository(session)
        with pytest.raises(ValueError):
            repo.add(_metadata())


class TestDataSourceRepository:
    def test_add_get_list_unique_per_tenant(self, session) -> None:
        repo = SqlAlchemyDataSourceRepository(session, tenant_id="tenant-a")
        d = _definition()
        repo.add(d)
        session.commit()
        loaded = repo.get_by_code("tenant-a", "src")
        assert loaded is not None and loaded.is_active is True
        assert len(repo.list_by_tenant("tenant-a", active_only=True)) == 1
        assert repo.exists_code("tenant-a", "src") is True
        # same code in another tenant is allowed
        other = SqlAlchemyDataSourceRepository(session, tenant_id="tenant-b")
        other.add(_definition(tenant="tenant-b"))
        session.commit()
        assert other.exists_code("tenant-b", "src") is True

    def test_update_lifecycle(self, session) -> None:
        repo = SqlAlchemyDataSourceRepository(session, tenant_id="tenant-a")
        d = _definition()
        repo.add(d)
        session.commit()
        loaded = repo.get_by_code("tenant-a", "src")
        assert loaded is not None
        loaded.deactivate()
        repo.update(loaded)
        session.commit()
        assert repo.get_by_code("tenant-a", "src").is_active is False

    def test_tenant_isolation(self, session) -> None:
        repo_a = SqlAlchemyDataSourceRepository(session, tenant_id="tenant-a")
        repo_b = SqlAlchemyDataSourceRepository(session, tenant_id="tenant-b")
        repo_a.add(_definition(tenant="tenant-a"))
        session.commit()
        assert repo_b.get_by_code("tenant-b", "src") is None
        assert repo_b.exists_code("tenant-b", "src") is False

    def test_unscoped_write_refused(self, session) -> None:
        repo = SqlAlchemyDataSourceRepository(session)
        with pytest.raises(ValueError):
            repo.add(_definition())


class TestGenerationRequestRepository:
    def test_add_update_get_by_key(self, session) -> None:
        repo = SqlAlchemyGenerationRequestRepository(session, tenant_id="tenant-a")
        r = _request()
        repo.add(r)
        session.commit()
        loaded = repo.get_by_key("tenant-a", "k-1")
        assert loaded is not None
        assert loaded.idempotency_key == IdempotencyKey("k-1")
        loaded.mark_completed("doc-9")
        repo.update(loaded)
        session.commit()
        again = repo.get_by_key("tenant-a", "k-1")
        assert again is not None and again.status == COMPLETED
        assert again.result_ref == "doc-9"

    def test_tenant_isolation(self, session) -> None:
        repo_a = SqlAlchemyGenerationRequestRepository(session, tenant_id="tenant-a")
        repo_b = SqlAlchemyGenerationRequestRepository(session, tenant_id="tenant-b")
        repo_a.add(_request(tenant="tenant-a"))
        session.commit()
        # same key is usable in another tenant (per-tenant uniqueness)
        repo_b.add(_request(tenant="tenant-b"))
        session.commit()
        assert repo_b.get_by_key("tenant-b", "k-1") is not None

    def test_unscoped_write_refused(self, session) -> None:
        repo = SqlAlchemyGenerationRequestRepository(session)
        with pytest.raises(ValueError):
            repo.add(_request())
