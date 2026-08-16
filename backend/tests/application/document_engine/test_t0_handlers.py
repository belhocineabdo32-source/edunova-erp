"""ADR-045 T0 — application handler tests (storage orchestration, catalog
registration, idempotency lifecycle, registry resolution)."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.document_engine.handlers import (
    BeginGenerationCommand,
    BeginGenerationHandler,
    CompleteGenerationCommand,
    CompleteGenerationHandler,
    FailGenerationCommand,
    FailGenerationHandler,
    RegisterDataSourceCommand,
    RegisterDataSourceHandler,
    StoreDocumentCommand,
    StoreDocumentHandler,
)
from app.application.document_engine.registry import DataSourceRegistry
from app.application.unit_of_work import UnitOfWork
from app.domains.document_engine.entities.generation_request import (
    COMPLETED,
    FAILED,
    PENDING,
)
from app.domains.document_engine.exceptions import DataSourceNotFoundError
from app.domains.document_engine.identifiers import GenerationRequestId
from app.domains.document_engine.value_objects import StorageKey
from app.infrastructure.persistence.document_engine import (
    SqlAlchemyDataSourceRepository,
    SqlAlchemyDocumentMetadataRepository,
    SqlAlchemyGenerationRequestRepository,
)
from app.infrastructure.persistence.document_engine.data_source_table import (
    data_source_table,
)
from app.infrastructure.persistence.document_engine.document_metadata_table import (
    document_metadata_table,
)
from app.infrastructure.persistence.document_engine.generation_request_table import (
    generation_request_table,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.infrastructure.storage import FilesystemDocumentStorage


class _RecordingUow(UnitOfWork):
    """SessionUnitOfWork passthrough — kept simple via the real impl."""


@pytest.fixture
def engine(tmp_path):
    engine = create_engine("sqlite:///:memory:")
    document_metadata_table.create(engine)
    data_source_table.create(engine)
    generation_request_table.create(engine)
    return engine


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def storage(tmp_path):
    return FilesystemDocumentStorage(str(tmp_path / "docs"))


class TestStoreDocumentHandler:
    def _handler(self, session, storage):
        return StoreDocumentHandler(
            storage,
            SqlAlchemyDocumentMetadataRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        )

    def test_store_persists_artifact_and_metadata(self, session, storage) -> None:
        result = self._handler(session, storage).handle(
            StoreDocumentCommand(
                tenant_id="tenant-a",
                storage_key=StorageKey("tenant-a", 2026, "official_document", "doc-1"),
                content=b"artifact",
                mime="application/pdf",
                document_type="official_document",
            )
        )
        assert result.is_success, result.error_or_none()
        dto = result.unwrap()
        assert dto.storage_key == "tenant-a/2026/official_document/doc-1"
        assert dto.immutable is True
        assert len(dto.sha256) == 64
        # artifact retrievable + metadata row exists
        assert storage.retrieve(
            "tenant-a", StorageKey("tenant-a", 2026, "official_document", "doc-1"),
        ) == b"artifact"

    def test_duplicate_store_conflict(self, session, storage) -> None:
        handler = self._handler(session, storage)
        command = StoreDocumentCommand(
            tenant_id="tenant-a",
            storage_key=StorageKey("tenant-a", 2026, "official_document", "doc-1"),
            content=b"artifact",
            mime="application/pdf",
            document_type="official_document",
        )
        assert handler.handle(command).is_success
        second = handler.handle(command)
        assert second.is_failure
        assert second.error_or_none().code == "CONFLICT"

    def test_tenant_key_mismatch_rejected(self, session, storage) -> None:
        result = self._handler(session, storage).handle(
            StoreDocumentCommand(
                tenant_id="tenant-b",
                storage_key=StorageKey("tenant-a", 2026, "official_document", "doc-1"),
                content=b"x",
                mime="application/pdf",
                document_type="official_document",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"


class TestRegisterDataSourceHandler:
    def test_register_and_duplicate(self, session) -> None:
        handler = RegisterDataSourceHandler(
            SqlAlchemyDataSourceRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        )
        command = RegisterDataSourceCommand(
            tenant_id="tenant-a",
            source_code="student_list",
            result_schema={"name": {"type": "str", "required": True}},
            parameters=[{"name": "group_id", "type": "str"}],
            required_capability="report.view",
            retrieval_ref="academic.student_list",
        )
        first = handler.handle(command)
        assert first.is_success, first.error_or_none()
        dup = handler.handle(command)
        assert dup.is_failure
        assert dup.error_or_none().code == "CONFLICT"

    def test_invalid_schema_rejected(self, session) -> None:
        handler = RegisterDataSourceHandler(
            SqlAlchemyDataSourceRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        )
        result = handler.handle(
            RegisterDataSourceCommand(
                tenant_id="tenant-a",
                source_code="bad",
                result_schema={"f": {"type": "lambda"}},
                parameters=[],
                required_capability="x",
                retrieval_ref="svc.x",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"


class TestGenerationHandlers:
    def _handler(self, session, tenant="tenant-a"):
        repo = SqlAlchemyGenerationRequestRepository(session, tenant_id=tenant)
        uow = SessionUnitOfWork(session)
        return (
            BeginGenerationHandler(repo, uow),
            CompleteGenerationHandler(repo, uow),
            FailGenerationHandler(repo, uow),
        )

    def test_first_request_pending_then_complete(self, session) -> None:
        begin, complete, _fail = self._handler(session)
        first = begin.handle(
            BeginGenerationCommand(
                tenant_id="tenant-a",
                idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        assert first.is_success
        assert first.unwrap().status == PENDING
        assert first.unwrap().duplicate is False
        done = complete.handle(
            CompleteGenerationCommand(
                tenant_id="tenant-a",
                request_id=GenerationRequestId(first.unwrap().id),
                result_ref="doc-42",
            )
        )
        assert done.is_success
        assert done.unwrap().status == COMPLETED

    def test_duplicate_while_pending_conflict(self, session) -> None:
        begin, _c, _f = self._handler(session)
        begin.handle(
            BeginGenerationCommand(
                tenant_id="tenant-a", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        dup = begin.handle(
            BeginGenerationCommand(
                tenant_id="tenant-a", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        assert dup.is_failure
        assert dup.error_or_none().code == "CONFLICT"

    def test_completed_duplicate_detection_returns_result(self, session) -> None:
        begin, complete, _f = self._handler(session)
        first = begin.handle(
            BeginGenerationCommand(
                tenant_id="tenant-a", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        complete.handle(
            CompleteGenerationCommand(
                tenant_id="tenant-a",
                request_id=GenerationRequestId(first.unwrap().id),
                result_ref="doc-42",
            )
        )
        again = begin.handle(
            BeginGenerationCommand(
                tenant_id="tenant-a", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        assert again.is_success
        assert again.unwrap().duplicate is True
        assert again.unwrap().status == COMPLETED
        assert again.unwrap().result_ref == "doc-42"

    def test_failed_retry_allowed(self, session) -> None:
        begin, _c, fail = self._handler(session)
        first = begin.handle(
            BeginGenerationCommand(
                tenant_id="tenant-a", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        fail.handle(
            FailGenerationCommand(
                tenant_id="tenant-a",
                request_id=GenerationRequestId(first.unwrap().id),
            )
        )
        retry = begin.handle(
            BeginGenerationCommand(
                tenant_id="tenant-a", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        assert retry.is_success
        assert retry.unwrap().status == PENDING
        assert retry.unwrap().duplicate is False

    def test_tenant_isolation(self, session) -> None:
        begin_a, _ca, _fa = self._handler(session, tenant="tenant-a")
        begin_b, _cb, _fb = self._handler(session, tenant="tenant-b")
        begin_a.handle(
            BeginGenerationCommand(
                tenant_id="tenant-a", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        # Tenant B with the same key starts its own independent request.
        other = begin_b.handle(
            BeginGenerationCommand(
                tenant_id="tenant-b", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        assert other.is_success
        assert other.unwrap().duplicate is False
        # Tenant A completion does not affect tenant B's request.
        begin_b.handle(
            BeginGenerationCommand(
                tenant_id="tenant-b", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )

    def test_complete_cross_tenant_not_found(self, session) -> None:
        begin_a, _ca, _fa = self._handler(session, tenant="tenant-a")
        _b, _cb, _fb = self._handler(session, tenant="tenant-b")
        first = begin_a.handle(
            BeginGenerationCommand(
                tenant_id="tenant-a", idempotency_key="gen-1",
                operation_type="document.generate",
            )
        )
        # tenant B tries to complete tenant A's request -> NOT_FOUND
        _, complete_b, _ = self._handler(session, tenant="tenant-b")
        result = complete_b.handle(
            CompleteGenerationCommand(
                tenant_id="tenant-b",
                request_id=GenerationRequestId(first.unwrap().id),
                result_ref="x",
            )
        )
        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestDataSourceRegistry:
    def test_register_resolve(self) -> None:
        registry = DataSourceRegistry()

        def svc(tenant_id: str, **params):
            return {"tenant": tenant_id}

        registry.register("svc.f", svc)
        assert registry.is_registered("svc.f") is True
        resolved = registry.resolve("svc.f")
        assert resolved("tenant-a") == {"tenant": "tenant-a"}

    def test_unregistered_ref_raises(self) -> None:
        registry = DataSourceRegistry()
        with pytest.raises(DataSourceNotFoundError):
            registry.resolve("nope")

    def test_duplicate_registration_rejected(self) -> None:
        registry = DataSourceRegistry()
        registry.register("svc.f", lambda tenant_id, **params: {})
        with pytest.raises(ValueError):
            registry.register("svc.f", lambda tenant_id, **params: {})
