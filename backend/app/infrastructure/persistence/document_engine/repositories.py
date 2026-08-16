from __future__ import annotations

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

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
from app.domains.document_engine.repositories import (
    DataSourceRepository,
    DocumentMetadataRepository,
    GenerationRequestRepository,
)
from app.domains.document_engine.value_objects import (
    IdempotencyKey,
    Sha256Hex,
    StorageKey,
)
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.document_engine.data_source_table import (
    data_source_table,
)
from app.infrastructure.persistence.document_engine.document_metadata_table import (
    document_metadata_table,
)
from app.infrastructure.persistence.document_engine.generation_request_table import (
    generation_request_table,
)


def _now():
    from datetime import datetime, timezone

    return datetime.now(timezone.utc)


class SqlAlchemyDocumentMetadataRepository(DocumentMetadataRepository):
    """ADR-045 T0 — tenant-scoped metadata repository. Records are final
    once stored (no update path by design)."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def get_by_id(self, id: DocumentMetadataId) -> DocumentMetadata | None:
        query = select(document_metadata_table).where(
            document_metadata_table.c.id == str(id)
        )
        if self._tenant_id is not None:
            query = query.where(
                document_metadata_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_entity(row) if row else None

    def exists_by_id(self, id: DocumentMetadataId) -> bool:
        return self.get_by_id(id) is not None

    def add(self, metadata: DocumentMetadata) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(document_metadata_table).values(
                id=str(metadata.id),
                tenant_id=metadata.tenant_id,
                document_type=metadata.document_type,
                storage_key=metadata.storage_key.value,
                sha256=metadata.sha256.value,
                mime=metadata.mime,
                size=metadata.size,
                immutable=metadata.immutable,
                created_at=metadata.created_at or now,
                created_by=metadata.created_by,
                updated_at=metadata.updated_at or now,
                updated_by=metadata.updated_by,
                version=metadata.version,
            )
        )

    def list_by_tenant(self, tenant_id: str) -> list[DocumentMetadata]:
        rows = self._session.execute(
            select(document_metadata_table)
            .where(document_metadata_table.c.tenant_id == tenant_id)
            .order_by(document_metadata_table.c.created_at)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    def get_by_storage_key(
        self, tenant_id: str, storage_key: str,
    ) -> DocumentMetadata | None:
        if self._tenant_id is not None and tenant_id != self._tenant_id:
            # tenant-scoped repository refuses cross-tenant lookups
            return None
        row = self._session.execute(
            select(document_metadata_table).where(
                document_metadata_table.c.tenant_id == tenant_id,
                document_metadata_table.c.storage_key == storage_key,
            )
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    @staticmethod
    def _row_to_entity(row) -> DocumentMetadata:
        metadata = DocumentMetadata(
            id=DocumentMetadataId(row["id"]),
            tenant_id=row["tenant_id"],
            document_type=row["document_type"],
            storage_key=StorageKey.parse(row["storage_key"]),
            sha256=Sha256Hex(row["sha256"]),
            mime=row["mime"],
            size=row["size"],
            immutable=row["immutable"],
            created_at=row["created_at"],
            created_by=row["created_by"],
            updated_at=row["updated_at"],
            updated_by=row["updated_by"],
        )
        metadata._version = row["version"]
        metadata._base_version = row["version"]
        return metadata


class SqlAlchemyDataSourceRepository(DataSourceRepository):
    """ADR-045 T0 — tenant-scoped catalog repository."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def get_by_id(
        self, id: DataSourceDefinitionId,
    ) -> DataSourceDefinition | None:
        query = select(data_source_table).where(
            data_source_table.c.id == str(id)
        )
        if self._tenant_id is not None:
            query = query.where(data_source_table.c.tenant_id == self._tenant_id)
        row = self._session.execute(query).mappings().first()
        return self._row_to_entity(row) if row else None

    def exists_by_id(self, id: DataSourceDefinitionId) -> bool:
        return self.get_by_id(id) is not None

    def add(self, definition: DataSourceDefinition) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._insert(definition)

    def update(self, definition: DataSourceDefinition) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        from sqlalchemy import update

        expected = definition._base_version
        result = self._session.execute(
            update(data_source_table)
            .where(data_source_table.c.id == str(definition.id))
            .where(data_source_table.c.tenant_id == self._tenant_id)
            .where(data_source_table.c.version == expected)
            .values(
                is_active=definition.is_active,
                result_schema=definition.result_schema,
                parameters=definition.parameters,
                required_capability=definition.required_capability,
                retrieval_ref=definition.retrieval_ref,
                updated_at=_now(),
                updated_by=definition.updated_by,
                version=definition.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="DataSourceDefinition",
                detail="DataSource definition was modified by another transaction",
            )
        definition._base_version = definition.version

    def list_by_tenant(
        self, tenant_id: str, *, active_only: bool = False,
    ) -> list[DataSourceDefinition]:
        query = select(data_source_table).where(
            data_source_table.c.tenant_id == tenant_id
        )
        if active_only:
            query = query.where(data_source_table.c.is_active.is_(True))
        rows = self._session.execute(
            query.order_by(data_source_table.c.source_code)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    def get_by_code(
        self, tenant_id: str, source_code: str,
    ) -> DataSourceDefinition | None:
        row = self._session.execute(
            select(data_source_table).where(
                data_source_table.c.tenant_id == tenant_id,
                data_source_table.c.source_code == source_code,
            )
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    def exists_code(self, tenant_id: str, source_code: str) -> bool:
        return self.get_by_code(tenant_id, source_code) is not None

    def _insert(self, definition: DataSourceDefinition) -> None:
        now = _now()
        self._session.execute(
            insert(data_source_table).values(
                id=str(definition.id),
                tenant_id=definition.tenant_id,
                source_code=definition.source_code,
                result_schema=definition.result_schema,
                parameters=definition.parameters,
                required_capability=definition.required_capability,
                retrieval_ref=definition.retrieval_ref,
                is_active=definition.is_active,
                created_at=definition.created_at or now,
                created_by=definition.created_by,
                updated_at=definition.updated_at or now,
                updated_by=definition.updated_by,
                version=definition.version,
            )
        )

    @staticmethod
    def _row_to_entity(row) -> DataSourceDefinition:
        definition = DataSourceDefinition(
            id=DataSourceDefinitionId(row["id"]),
            tenant_id=row["tenant_id"],
            source_code=row["source_code"],
            result_schema=row["result_schema"],
            parameters=row["parameters"],
            required_capability=row["required_capability"],
            retrieval_ref=row["retrieval_ref"],
            is_active=row["is_active"],
            created_at=row["created_at"],
            created_by=row["created_by"],
            updated_at=row["updated_at"],
            updated_by=row["updated_by"],
        )
        definition._version = row["version"]
        definition._base_version = row["version"]
        return definition


class SqlAlchemyGenerationRequestRepository(GenerationRequestRepository):
    """ADR-045 T0 — tenant-scoped idempotency repository."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def get_by_id(self, id: GenerationRequestId) -> GenerationRequest | None:
        query = select(generation_request_table).where(
            generation_request_table.c.id == str(id)
        )
        if self._tenant_id is not None:
            query = query.where(
                generation_request_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_entity(row) if row else None

    def exists_by_id(self, id: GenerationRequestId) -> bool:
        return self.get_by_id(id) is not None

    def add(self, request: GenerationRequest) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(generation_request_table).values(
                id=str(request.id),
                tenant_id=request.tenant_id,
                idempotency_key=request.idempotency_key.value,
                operation_type=request.operation_type,
                status=request.status,
                result_ref=request.result_ref,
                request_ref=request.request_ref,
                created_at=request.created_at or now,
                completed_at=request.completed_at,
                updated_at=request.updated_at or now,
                version=request.version,
            )
        )

    def update(self, request: GenerationRequest) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        from sqlalchemy import update

        expected = request._base_version
        result = self._session.execute(
            update(generation_request_table)
            .where(generation_request_table.c.id == str(request.id))
            .where(generation_request_table.c.tenant_id == self._tenant_id)
            .where(generation_request_table.c.version == expected)
            .values(
                status=request.status,
                result_ref=request.result_ref,
                request_ref=request.request_ref,
                completed_at=request.completed_at,
                updated_at=_now(),
                version=request.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="GenerationRequest",
                detail="Generation request was modified by another transaction",
            )
        request._base_version = request.version

    def get_by_key(
        self, tenant_id: str, idempotency_key: str,
    ) -> GenerationRequest | None:
        row = self._session.execute(
            select(generation_request_table).where(
                generation_request_table.c.tenant_id == tenant_id,
                generation_request_table.c.idempotency_key == idempotency_key,
            )
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    @staticmethod
    def _row_to_entity(row) -> GenerationRequest:
        request = GenerationRequest(
            id=GenerationRequestId(row["id"]),
            tenant_id=row["tenant_id"],
            idempotency_key=IdempotencyKey(row["idempotency_key"]),
            operation_type=row["operation_type"],
            status=row["status"],
            result_ref=row["result_ref"],
            request_ref=row["request_ref"],
            created_at=row["created_at"],
            completed_at=row["completed_at"],
            updated_at=row["updated_at"],
        )
        request._version = row["version"]
        request._base_version = row["version"]
        return request
