"""ADR-045 T3 — generic Official Document handlers.

Generate pipeline (idempotent via the T0 GenerationRequest foundation):
  authorized data (typed source) → T1 template version → structured
  historical snapshot (config at time T) → render (HTML/PDF) → immutable
  artifact (T0 storage) → Official Document (GENERATED) → audit.

Finalize: GENERATED → FINAL (content already immutable).
Download: tenant-scoped retrieval + SHA-256 integrity verification.

Template Version ≠ Historical Snapshot ≠ Rendered Immutable Document
(ADR-044 Q12) — all three are preserved distinctly.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.application.document_engine.data_sources import resolve_data_source
from app.application.document_engine.rendering import (
    render_html_to_pdf,
    render_template_html,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.document_engine.entities.generation_request import (
    COMPLETED,
)
from app.domains.document_engine.entities.official_document import (
    DocumentAuditEvent,
    OfficialDocument,
    OfficialDocumentSnapshot,
)
from app.domains.document_engine.exceptions import (
    InvalidBindingError,
    InvalidDataSourceDefinitionError,
)
from app.domains.document_engine.storage import DocumentStorage
from app.domains.document_engine.value_objects import StorageKey
from app.domains.shared.result import Failure, Result
from app.infrastructure.persistence.document_engine.repositories import (
    SqlAlchemyGenerationRequestRepository,
)
from app.infrastructure.persistence.document_engine.official_document_repositories import (
    SqlAlchemyDocumentAuditRepository,
    SqlAlchemyOfficialDocumentRepository,
    SqlAlchemyOfficialDocumentSnapshotRepository,
)
from app.infrastructure.persistence.document_engine.template_repositories import (
    SqlAlchemyTemplateDefinitionRepository,
    SqlAlchemyTemplateVersionRepository,
)


@dataclass(frozen=True)
class GenerateOfficialDocumentCommand:
    tenant_id: str
    document_type: str = "official_document"
    template_id: str = ""
    template_version: int = 1
    locale: str | None = None
    data_source_code: str | None = None
    parameters: dict[str, Any] | None = None
    source_ref: str | None = None
    idempotency_key: str = ""
    retention_class: str = "official"
    retention_policy_ref: str | None = None
    replaces_document_id: str | None = None
    created_by: str | None = None


class GenerateOfficialDocumentHandler:
    def __init__(
        self,
        documents: SqlAlchemyOfficialDocumentRepository,
        snapshots: SqlAlchemyOfficialDocumentSnapshotRepository,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
        generation_requests: SqlAlchemyGenerationRequestRepository,
        audit: SqlAlchemyDocumentAuditRepository,
        storage: DocumentStorage,
        uow: UnitOfWork,
        session,
    ) -> None:
        self._documents = documents
        self._snapshots = snapshots
        self._versions = versions
        self._definitions = definitions
        self._generation_requests = generation_requests
        self._audit = audit
        self._storage = storage
        self._uow = uow
        self._session = session

    def _fail_request(self, request) -> None:
        """Transition the idempotency request to FAILED so retries are
        allowed (T0 semantics: FAILED → retry). Never touches Finance.
        Reloads the request first (ConcurrencyToken base freshness)."""
        if request is None:
            return
        current = self._generation_requests.get_by_key(
            request.tenant_id, request.idempotency_key.value,
        )
        if current is not None and current.status == "PENDING":
            current.mark_failed()
            self._generation_requests.update(current)
            self._uow.commit()

    def handle(
        self, command: GenerateOfficialDocumentCommand,
    ) -> Result[OfficialDocument, Failure]:
        # 1. idempotency: completed request → return the existing document
        existing_request = self._generation_requests.get_by_key(
            command.tenant_id, command.idempotency_key,
        )
        if existing_request is not None and existing_request.status == COMPLETED:
            if existing_request.result_ref:
                doc = self._documents.get_by_id(existing_request.result_ref)
                if doc is not None:
                    return Result.success(doc)
        request = None
        if existing_request is None:
            from app.domains.document_engine.entities.generation_request import (
                GenerationRequest,
            )

            request = GenerationRequest.create(
                tenant_id=command.tenant_id,
                idempotency_key=command.idempotency_key,
                operation_type="official_document.generate",
            )
            self._generation_requests.add(request)
        elif existing_request.status == "PENDING":
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message="A generation request with this idempotency key is already in flight",
                )
            )
        else:  # FAILED → retry
            existing_request.retry()
            request = existing_request
            self._generation_requests.update(request)

        try:
            # 2. load template version + definition (same tenant)
            version = self._versions.get_by_number(
                command.template_id, command.template_version,
            )
            if version is None or version.tenant_id != command.tenant_id:
                return Result.failure(
                    Failure(code="VALIDATION", message="Template version not found in tenant")
                )
            definition = (
                self._definitions.get_by_id(version.definition_id)
                if version.definition_id else None
            )
            if definition is None:
                return Result.failure(Failure(code="VALIDATION", message="Template version has no definition"))

            # 3. authorized typed payload: from a typed data source when
            # provided, otherwise the caller-supplied parameters (validated
            # against the template's allowed schema by the renderer)
            payload: dict[str, Any] = {}
            if command.data_source_code:
                payload = resolve_data_source(
                    command.tenant_id, self._session,
                    command.data_source_code, command.parameters or {},
                )
            else:
                payload = command.parameters or {}

            # 4. render
            html, effective_locale = render_template_html(
                body_html=definition.body_html,
                allowed_schema=json.loads(definition.allowed_schema),
                bindings=json.loads(definition.bindings),
                localization_variants=json.loads(definition.localization_variants),
                payload=payload,
                locale=command.locale,
            )
            artifact: bytes
            mime: str
            if "pdf" in json.loads(definition.output_capabilities):
                try:
                    artifact = render_html_to_pdf(html=html)
                    mime = "application/pdf"
                except RuntimeError:
                    # fall back to the HTML artifact only when the PDF
                    # runtime is unavailable (Windows dev without GTK) —
                    # documented; Docker/Linux validates the PDF path.
                    artifact = html.encode("utf-8")
                    mime = "text/html"
            else:
                artifact = html.encode("utf-8")
                mime = "text/html"

            # 5. structured historical snapshot (config at time T)
            sha256 = hashlib.sha256(artifact).hexdigest()
            snapshot = OfficialDocumentSnapshot.create(
                tenant_id=command.tenant_id,
                document_id="",  # set after document id is known
                template_id=command.template_id,
                template_version=command.template_version,
                template_definition=definition.body_html,
                locale=effective_locale,
                asset_versions={},
                parameters=command.parameters or {},
                source_context={
                    "source_ref": command.source_ref,
                    "data_source_code": command.data_source_code,
                    "payload_fields": sorted(payload.keys()),
                },
                rendering_metadata={
                    "output": mime,
                    "template_definition_id": definition.id,
                    "definition_content_hash": hashlib.sha256(
                        definition.body_html.encode("utf-8")
                    ).hexdigest(),
                },
            )

            # 6. immutable artifact via the T0 storage abstraction
            import uuid

            document_id = str(uuid.uuid4())
            storage_key = StorageKey(
                command.tenant_id,
                datetime.now().year,
                "official_document",
                document_id,
            )
            self._storage.store(
                tenant_id=command.tenant_id,
                storage_key=storage_key,
                content=artifact,
                mime=mime,
            )
            document = OfficialDocument.create(
                tenant_id=command.tenant_id,
                source_ref=command.source_ref,
                artifact_storage_key=storage_key.value,
                sha256=sha256,
                mime=mime,
                size=len(artifact),
                retention_class=command.retention_class,
                retention_policy_ref=command.retention_policy_ref,
                replaces_document_id=command.replaces_document_id,
                generated_by=command.created_by,
                document_id=document_id,
            )
            snapshot.document_id = document.id

            # 7. persist document + snapshot + audit
            self._documents.add(document)
            self._snapshots.add(snapshot)
            document.snapshot_id = snapshot.id
            self._audit.add(
                DocumentAuditEvent.create(
                    tenant_id=command.tenant_id,
                    event="official_document.generated",
                    document_id=document.id,
                    actor=command.created_by,
                    details={
                        "template_version": command.template_version,
                        "locale": effective_locale,
                        "mime": mime,
                        "size": len(artifact),
                        "sha256": sha256,
                    },
                )
            )
            self._uow.commit()
            # complete the idempotency request after commit
            completed = self._generation_requests.get_by_key(
                command.tenant_id, command.idempotency_key,
            )
            if completed is not None and completed.status == "PENDING":
                completed.mark_completed(document.id)
                self._generation_requests.update(completed)
                self._uow.commit()
            return Result.success(document)
        except (InvalidBindingError, InvalidDataSourceDefinitionError, ValueError) as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        except Exception as exc:  # storage/integrity failures
            return Result.failure(Failure(code="INTERNAL", message=str(exc)))


@dataclass(frozen=True)
class FinalizeOfficialDocumentCommand:
    tenant_id: str
    document_id: str
    finalized_by: str | None = None


class FinalizeOfficialDocumentHandler:
    def __init__(
        self,
        documents: SqlAlchemyOfficialDocumentRepository,
        audit: SqlAlchemyDocumentAuditRepository,
        uow: UnitOfWork,
    ) -> None:
        self._documents = documents
        self._audit = audit
        self._uow = uow

    def handle(
        self, command: FinalizeOfficialDocumentCommand,
    ) -> Result[OfficialDocument, Failure]:
        document = self._documents.get_by_id(command.document_id)
        if document is None or document.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Official document not found in tenant"))
        try:
            document.finalize(command.finalized_by)
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._documents.update(document)
        self._audit.add(
            DocumentAuditEvent.create(
                tenant_id=command.tenant_id,
                event="official_document.finalized",
                document_id=document.id,
                actor=command.finalized_by,
            )
        )
        self._uow.commit()
        return Result.success(document)


class ListOfficialDocumentsHandler:
    def __init__(self, documents: SqlAlchemyOfficialDocumentRepository) -> None:
        self._documents = documents

    def handle(self, tenant_id: str) -> list[OfficialDocument]:
        return self._documents.list_by_tenant(tenant_id)


class GetOfficialDocumentHandler:
    def __init__(self, documents: SqlAlchemyOfficialDocumentRepository) -> None:
        self._documents = documents

    def handle(
        self, tenant_id: str, document_id: str,
    ) -> Result[OfficialDocument, Failure]:
        document = self._documents.get_by_id(document_id)
        if document is None or document.tenant_id != tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Official document not found in tenant"))
        return Result.success(document)


@dataclass(frozen=True)
class DownloadOfficialDocumentCommand:
    tenant_id: str
    document_id: str
    downloaded_by: str | None = None


class DownloadOfficialDocumentHandler:
    """Tenant-scoped retrieval with SHA-256 integrity verification."""

    def __init__(
        self,
        documents: SqlAlchemyOfficialDocumentRepository,
        audit: SqlAlchemyDocumentAuditRepository,
        storage: DocumentStorage,
        uow: UnitOfWork,
    ) -> None:
        self._documents = documents
        self._audit = audit
        self._storage = storage
        self._uow = uow

    def handle(
        self, command: DownloadOfficialDocumentCommand,
    ) -> Result[tuple[bytes, str, str], Failure]:
        """Returns (artifact_bytes, mime, filename)."""
        document = self._documents.get_by_id(command.document_id)
        if document is None or document.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Official document not found in tenant"))
        try:
            key = StorageKey.parse(document.artifact_storage_key)
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        artifact = self._storage.retrieve(command.tenant_id, key)
        if artifact is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message="Artifact missing (storage/database inconsistency)")
            )
        actual = hashlib.sha256(artifact).hexdigest()
        if actual != document.sha256:
            return Result.failure(
                Failure(code="INTEGRITY", message="Artifact checksum mismatch — corrupted document")
            )
        ext = "pdf" if document.mime == "application/pdf" else "html"
        self._audit.add(
            DocumentAuditEvent.create(
                tenant_id=command.tenant_id,
                event="official_document.downloaded",
                document_id=document.id,
                actor=command.downloaded_by,
            )
        )
        self._uow.commit()
        return Result.success((artifact, document.mime, f"document-{document.id[:8]}.{ext}"))
