"""ADR-045 T0 — application handlers for the Document Engine foundations.

Internal services only — no public business APIs exist in T0. Each
handler is tenant-scoped and preserves domain ownership (the engine
stores metadata about artifacts; it never mutates any business domain).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.application.document_engine.dtos import (
    DataSourceDefinitionDTO,
    DocumentMetadataDTO,
    GenerationRequestDTO,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.document_engine.entities.data_source_definition import (
    DataSourceDefinition,
)
from app.domains.document_engine.entities.document_metadata import (
    DocumentMetadata,
)
from app.domains.document_engine.entities.generation_request import (
    COMPLETED,
    PENDING,
    GenerationRequest,
)
from app.domains.document_engine.exceptions import (
    InvalidDataSourceDefinitionError,
    InvalidGenerationStateError,
)
from app.domains.document_engine.identifiers import GenerationRequestId
from app.domains.document_engine.repositories import (
    DataSourceRepository,
    DocumentMetadataRepository,
    GenerationRequestRepository,
)
from app.domains.document_engine.storage import DocumentStorage
from app.domains.document_engine.value_objects import (
    Sha256Hex,
    StorageKey,
)
from app.domains.shared.result import Failure, Result


# --------------------------------------------------------------------------
# StoreDocumentHandler — storage + metadata (idempotent by storage key)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class StoreDocumentCommand:
    tenant_id: str
    storage_key: StorageKey
    content: bytes
    mime: str
    document_type: str
    immutable: bool = True
    created_by: str | None = None


class StoreDocumentHandler:
    def __init__(
        self,
        storage: DocumentStorage,
        metadata_repository: DocumentMetadataRepository,
        uow: UnitOfWork,
    ) -> None:
        self._storage = storage
        self._repository = metadata_repository
        self._uow = uow

    def handle(
        self, command: StoreDocumentCommand,
    ) -> Result[DocumentMetadataDTO, Failure]:
        from app.domains.document_engine.exceptions import (
            ArtifactAlreadyExistsError,
        )

        try:
            artifact = self._storage.store(
                tenant_id=command.tenant_id,
                storage_key=command.storage_key,
                content=command.content,
                mime=command.mime,
            )
        except ArtifactAlreadyExistsError as exc:
            return Result.failure(Failure(code="CONFLICT", message=str(exc)))
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        try:
            metadata = DocumentMetadata.create(
                tenant_id=command.tenant_id,
                document_type=command.document_type,
                storage_key=command.storage_key,
                sha256=Sha256Hex(artifact.sha256),
                mime=command.mime,
                size=artifact.size,
                immutable=command.immutable,
            )
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        try:
            self._repository.add(metadata)
            self._uow.commit()
        except Exception as exc:  # duplicate key race etc.
            return Result.failure(Failure(code="CONFLICT", message=str(exc)))
        return Result.success(
            DocumentMetadataDTO(
                id=str(metadata.id),
                tenant_id=metadata.tenant_id,
                document_type=metadata.document_type,
                storage_key=metadata.storage_key.value,
                sha256=metadata.sha256.value,
                mime=metadata.mime,
                size=metadata.size,
                immutable=metadata.immutable,
                created_at=metadata.created_at,
            )
        )


# --------------------------------------------------------------------------
# RegisterDataSourceHandler — catalog foundation
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class RegisterDataSourceCommand:
    tenant_id: str
    source_code: str
    result_schema: dict[str, Any]
    parameters: list[dict[str, Any]]
    required_capability: str
    retrieval_ref: str
    is_active: bool = True


class RegisterDataSourceHandler:
    def __init__(
        self,
        repository: DataSourceRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(
        self, command: RegisterDataSourceCommand,
    ) -> Result[DataSourceDefinitionDTO, Failure]:
        if self._repository.exists_code(
            command.tenant_id, command.source_code,
        ):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=(
                        f"Data source code {command.source_code!r} already "
                        "exists in tenant"
                    ),
                )
            )
        try:
            definition = DataSourceDefinition.create(
                tenant_id=command.tenant_id,
                source_code=command.source_code,
                result_schema=command.result_schema,
                parameters=command.parameters,
                required_capability=command.required_capability,
                retrieval_ref=command.retrieval_ref,
                is_active=command.is_active,
            )
        except (InvalidDataSourceDefinitionError, ValueError) as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._repository.add(definition)
        self._uow.commit()
        return Result.success(
            DataSourceDefinitionDTO(
                id=str(definition.id),
                tenant_id=definition.tenant_id,
                source_code=definition.source_code,
                result_schema=definition.result_schema,
                parameters=definition.parameters,
                required_capability=definition.required_capability,
                retrieval_ref=definition.retrieval_ref,
                is_active=definition.is_active,
            )
        )


# --------------------------------------------------------------------------
# Idempotency handlers — generic generation-request lifecycle
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class BeginGenerationCommand:
    tenant_id: str
    idempotency_key: str
    operation_type: str
    request_ref: str | None = None


class BeginGenerationHandler:
    def __init__(
        self,
        repository: GenerationRequestRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(
        self, command: BeginGenerationCommand,
    ) -> Result[GenerationRequestDTO, Failure]:
        existing = self._repository.get_by_key(
            command.tenant_id, command.idempotency_key,
        )
        if existing is not None:
            if existing.status == PENDING:
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            "A generation request with this idempotency key "
                            "is already in flight"
                        ),
                    )
                )
            if existing.status == COMPLETED:
                return Result.success(
                    self._to_dto(existing, duplicate=True)
                )
            # FAILED -> safe retry: reuse the request for a new attempt.
            existing.retry()
            self._repository.update(existing)
            self._uow.commit()
            return Result.success(self._to_dto(existing))
        request = GenerationRequest.create(
            tenant_id=command.tenant_id,
            idempotency_key=command.idempotency_key,
            operation_type=command.operation_type,
            request_ref=command.request_ref,
        )
        self._repository.add(request)
        self._uow.commit()
        return Result.success(self._to_dto(request))

    @staticmethod
    def _to_dto(
        request: GenerationRequest, *, duplicate: bool = False,
    ) -> GenerationRequestDTO:
        return GenerationRequestDTO(
            id=str(request.id),
            tenant_id=request.tenant_id,
            idempotency_key=request.idempotency_key.value,
            operation_type=request.operation_type,
            status=request.status,
            result_ref=request.result_ref,
            request_ref=request.request_ref,
            duplicate=duplicate,
        )


@dataclass(frozen=True)
class CompleteGenerationCommand:
    tenant_id: str
    request_id: GenerationRequestId
    result_ref: str


class CompleteGenerationHandler:
    def __init__(
        self,
        repository: GenerationRequestRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(
        self, command: CompleteGenerationCommand,
    ) -> Result[GenerationRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Generation request {command.request_id} not found in tenant",
                )
            )
        try:
            request.mark_completed(command.result_ref)
        except InvalidGenerationStateError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._repository.update(request)
        self._uow.commit()
        return Result.success(
            BeginGenerationHandler._to_dto(request)
        )


@dataclass(frozen=True)
class FailGenerationCommand:
    tenant_id: str
    request_id: GenerationRequestId


class FailGenerationHandler:
    def __init__(
        self,
        repository: GenerationRequestRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._uow = uow

    def handle(
        self, command: FailGenerationCommand,
    ) -> Result[GenerationRequestDTO, Failure]:
        request = self._repository.get_by_id(command.request_id)
        if request is None or request.tenant_id != command.tenant_id:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Generation request {command.request_id} not found in tenant",
                )
            )
        try:
            request.mark_failed()
        except InvalidGenerationStateError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._repository.update(request)
        self._uow.commit()
        return Result.success(
            BeginGenerationHandler._to_dto(request)
        )
