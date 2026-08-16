from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.document_engine.entities.data_source_definition import (
    DataSourceDefinition,
)
from app.domains.document_engine.entities.document_metadata import (
    DocumentMetadata,
)
from app.domains.document_engine.entities.generation_request import (
    GenerationRequest,
)
from app.domains.document_engine.identifiers import (
    DataSourceDefinitionId,
    DocumentMetadataId,
    GenerationRequestId,
)
from app.domains.shared.read_repository import IReadRepository


class DocumentMetadataRepository(IReadRepository[DocumentMetadata, DocumentMetadataId], ABC):
    """ADR-045 T0 — tenant-scoped document metadata contract (no updates:
    metadata records are final once stored)."""

    @abstractmethod
    def add(self, metadata: DocumentMetadata) -> None: ...

    @abstractmethod
    def list_by_tenant(self, tenant_id: str) -> list[DocumentMetadata]: ...

    @abstractmethod
    def get_by_storage_key(
        self, tenant_id: str, storage_key: str,
    ) -> DocumentMetadata | None: ...


class DataSourceRepository(IReadRepository[DataSourceDefinition, DataSourceDefinitionId], ABC):
    """ADR-045 T0 — tenant-scoped data source catalog contract."""

    @abstractmethod
    def add(self, definition: DataSourceDefinition) -> None: ...

    @abstractmethod
    def update(self, definition: DataSourceDefinition) -> None: ...

    @abstractmethod
    def list_by_tenant(
        self, tenant_id: str, *, active_only: bool = False,
    ) -> list[DataSourceDefinition]: ...

    @abstractmethod
    def get_by_code(
        self, tenant_id: str, source_code: str,
    ) -> DataSourceDefinition | None: ...

    @abstractmethod
    def exists_code(self, tenant_id: str, source_code: str) -> bool: ...


class GenerationRequestRepository(IReadRepository[GenerationRequest, GenerationRequestId], ABC):
    """ADR-045 T0 — tenant-scoped idempotency request contract."""

    @abstractmethod
    def add(self, request: GenerationRequest) -> None: ...

    @abstractmethod
    def update(self, request: GenerationRequest) -> None: ...

    @abstractmethod
    def get_by_key(
        self, tenant_id: str, idempotency_key: str,
    ) -> GenerationRequest | None: ...
