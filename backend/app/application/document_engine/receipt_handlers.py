"""ADR-045 T5 — Payment Receipt handlers.

Workflow (BR-FIN-035):
  Finance payment (recorded/confirmed — authoritative)
    → receipt config (published template + optional numbering)
    → finance.receipt_data typed source (read-only)
    → optional receipt number (controlled per-tenant sequence)
    → T3 historical snapshot (template version + definition + locale +
      parameters incl. payment_id + receipt_number + source context)
    → T1 render → immutable artifact (T0 storage)
    → T3 OfficialDocument (document_type='payment_receipt') + audit
    → idempotent via the T0 GenerationRequest foundation

Finance is NEVER mutated: no payment creation/rollback/balance changes.
Payment state semantics (documented): the Finance Payment has no separate
confirmation status — payment row existence (RecordPayment flow with
paid_at) IS the authoritative recorded/confirmed transaction.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime

from app.application.document_engine.data_sources import resolve_data_source
from app.application.document_engine.rendering import (
    render_html_to_pdf,
    render_template_html,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.document_engine.entities.generation_request import (
    COMPLETED,
    GenerationRequest,
)
from app.domains.document_engine.entities.official_document import (
    DocumentAuditEvent,
    OfficialDocument,
    OfficialDocumentSnapshot,
)
from app.domains.document_engine.entities.receipt_config import ReceiptConfig
from app.domains.document_engine.exceptions import (
    InvalidBindingError,
    InvalidDataSourceDefinitionError,
)
from app.domains.document_engine.storage import DocumentStorage
from app.domains.document_engine.value_objects import StorageKey
from app.domains.shared.result import Failure, Result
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
    SqlAlchemyTemplateVersionRepository,
)


# --------------------------------------------------------------------------
# Receipt configuration
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ConfigureReceiptCommand:
    tenant_id: str
    template_id: str
    template_version: int
    locale: str | None = None
    numbering_enabled: bool = False
    numbering_prefix: str = "REC-"


class ConfigureReceiptHandler:
    def __init__(
        self,
        configs: SqlAlchemyReceiptConfigRepository,
        versions: SqlAlchemyTemplateVersionRepository,
        uow: UnitOfWork,
    ) -> None:
        self._configs = configs
        self._versions = versions
        self._uow = uow

    def handle(self, command: ConfigureReceiptCommand) -> Result[ReceiptConfig, Failure]:
        version = self._versions.get_by_number(
            command.template_id, command.template_version,
        )
        if version is None or version.tenant_id != command.tenant_id:
            return Result.failure(
                Failure(code="VALIDATION", message="Referenced template version not found in tenant")
            )
        existing = self._configs.get_by_tenant(command.tenant_id)
        try:
            if existing is None:
                config = ReceiptConfig.create(
                    tenant_id=command.tenant_id,
                    template_id=command.template_id,
                    template_version=command.template_version,
                    locale=command.locale,
                    numbering_enabled=command.numbering_enabled,
                    numbering_prefix=command.numbering_prefix,
                )
                self._configs.add(config)
            else:
                existing.apply_update(
                    {
                        "template_id": command.template_id,
                        "template_version": command.template_version,
                        "locale": command.locale,
                        "numbering_enabled": command.numbering_enabled,
                        "numbering_prefix": command.numbering_prefix,
                    }
                )
                self._configs.update(existing)
                config = existing
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._uow.commit()
        return Result.success(config)


class GetReceiptConfigHandler:
    def __init__(self, configs: SqlAlchemyReceiptConfigRepository) -> None:
        self._configs = configs

    def handle(self, tenant_id: str) -> ReceiptConfig | None:
        return self._configs.get_by_tenant(tenant_id)


# --------------------------------------------------------------------------
# Receipt generation
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class GenerateReceiptCommand:
    tenant_id: str
    payment_id: str
    idempotency_key: str
    created_by: str | None = None


class GenerateReceiptHandler:
    def __init__(
        self,
        configs: SqlAlchemyReceiptConfigRepository,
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
        self._configs = configs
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

    def handle(self, command: GenerateReceiptCommand) -> Result[OfficialDocument, Failure]:
        # idempotency: completed request → the existing receipt
        existing_request = self._generation_requests.get_by_key(
            command.tenant_id, command.idempotency_key,
        )
        if existing_request is not None and existing_request.status == COMPLETED:
            if existing_request.result_ref:
                receipt = self._documents.get_by_id(existing_request.result_ref)
                if receipt is not None:
                    return Result.success(receipt)
        request = None
        if existing_request is None:
            request = GenerationRequest.create(
                tenant_id=command.tenant_id,
                idempotency_key=command.idempotency_key,
                operation_type="receipt.generate",
            )
            self._generation_requests.add(request)
        elif existing_request.status == "PENDING":
            return Result.failure(
                Failure(code="CONFLICT", message="A receipt generation request with this idempotency key is already in flight")
            )
        else:  # FAILED → safe retry
            existing_request.retry()
            request = existing_request
            self._generation_requests.update(request)

        try:
            config = self._configs.get_by_tenant(command.tenant_id)
            if config is None:
                self._fail_request(request)
                return Result.failure(
                    Failure(code="VALIDATION", message="Receipt configuration is not set — configure a published template first")
                )
            version = self._versions.get_by_number(
                config.template_id, config.template_version,
            )
            if version is None or version.tenant_id != command.tenant_id:
                self._fail_request(request)
                return Result.failure(Failure(code="VALIDATION", message="Receipt template version not found in tenant"))
            definition = (
                self._definitions.get_by_id(version.definition_id)
                if version.definition_id else None
            )
            if definition is None:
                self._fail_request(request)
                return Result.failure(Failure(code="VALIDATION", message="Receipt template version has no definition"))

            # optional receipt number (controlled per-tenant sequence)
            receipt_number = config.issue_number()
            if receipt_number is not None:
                self._configs.update(config)

            # authoritative Finance receipt data (read-only; the engine's
            # computed receipt number is injected after retrieval — it is a
            # document-engine concept, not a Finance query parameter)
            payload = resolve_data_source(
                command.tenant_id, self._session,
                "finance.receipt_data",
                {"payment_id": command.payment_id},
            )
            payload["receipt_number"] = receipt_number

            # render (HTML or PDF per template capabilities)
            html, effective_locale = render_template_html(
                body_html=definition.body_html,
                allowed_schema=json.loads(definition.allowed_schema),
                bindings=json.loads(definition.bindings),
                localization_variants=json.loads(definition.localization_variants),
                payload=payload,
                locale=config.locale,
            )
            artifact: bytes
            mime: str
            if "pdf" in json.loads(definition.output_capabilities):
                try:
                    artifact = render_html_to_pdf(html=html)
                    mime = "application/pdf"
                except RuntimeError:
                    artifact = html.encode("utf-8")
                    mime = "text/html"
            else:
                artifact = html.encode("utf-8")
                mime = "text/html"

            sha256 = hashlib.sha256(artifact).hexdigest()
            import uuid

            document_id = str(uuid.uuid4())
            storage_key = StorageKey(
                command.tenant_id, datetime.now().year,
                "payment_receipt", document_id,
            )
            self._storage.store(
                tenant_id=command.tenant_id,
                storage_key=storage_key,
                content=artifact,
                mime=mime,
            )
            document = OfficialDocument.create(
                tenant_id=command.tenant_id,
                document_type="payment_receipt",
                source_ref=command.payment_id,
                artifact_storage_key=storage_key.value,
                sha256=sha256,
                mime=mime,
                size=len(artifact),
                generated_by=command.created_by,
                document_id=document_id,
            )
            snapshot = OfficialDocumentSnapshot.create(
                tenant_id=command.tenant_id,
                document_id=document.id,
                template_id=config.template_id,
                template_version=config.template_version,
                template_definition=definition.body_html,
                locale=effective_locale,
                asset_versions={},
                parameters={"payment_id": command.payment_id, "receipt_number": receipt_number},
                source_context={
                    "source_ref": command.payment_id,
                    "data_source_code": "finance.receipt_data",
                    "document_type": "payment_receipt",
                },
                rendering_metadata={
                    "output": mime,
                    "template_definition_id": definition.id,
                    "definition_content_hash": hashlib.sha256(
                        definition.body_html.encode("utf-8")
                    ).hexdigest(),
                },
            )
            self._documents.add(document)
            self._snapshots.add(snapshot)
            document.snapshot_id = snapshot.id
            self._audit.add(
                DocumentAuditEvent.create(
                    tenant_id=command.tenant_id,
                    event="receipt.generated",
                    document_id=document.id,
                    actor=command.created_by,
                    details={
                        "payment_id": command.payment_id,
                        "receipt_number": receipt_number,
                        "template_version": config.template_version,
                        "locale": effective_locale,
                        "mime": mime,
                        "size": len(artifact),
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
            self._fail_request(request)
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        except Exception as exc:
            self._fail_request(request)
            return Result.failure(Failure(code="INTERNAL", message=str(exc)))


# --------------------------------------------------------------------------
# Receipt listing / retrieval (T3 OfficialDocument surface, receipt type)
# --------------------------------------------------------------------------

class ListReceiptsHandler:
    def __init__(self, documents: SqlAlchemyOfficialDocumentRepository) -> None:
        self._documents = documents

    def handle(self, tenant_id: str) -> list[OfficialDocument]:
        return [
            d for d in self._documents.list_by_tenant(tenant_id)
            if d.document_type == "payment_receipt"
        ]


class GetReceiptHandler:
    def __init__(self, documents: SqlAlchemyOfficialDocumentRepository) -> None:
        self._documents = documents

    def handle(
        self, tenant_id: str, document_id: str,
    ) -> Result[OfficialDocument, Failure]:
        document = self._documents.get_by_id(document_id)
        if document is None or document.tenant_id != tenant_id or document.document_type != "payment_receipt":
            return Result.failure(Failure(code="NOT_FOUND", message="Receipt not found in tenant"))
        return Result.success(document)


@dataclass(frozen=True)
class DownloadReceiptCommand:
    tenant_id: str
    document_id: str
    downloaded_by: str | None = None


class DownloadReceiptHandler:
    """Controlled download with SHA-256 integrity verification (T3)."""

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
        self, command: DownloadReceiptCommand,
    ) -> Result[tuple[bytes, str, str], Failure]:
        document = self._documents.get_by_id(command.document_id)
        if document is None or document.tenant_id != command.tenant_id or document.document_type != "payment_receipt":
            return Result.failure(Failure(code="NOT_FOUND", message="Receipt not found in tenant"))
        try:
            key = StorageKey.parse(document.artifact_storage_key)
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        artifact = self._storage.retrieve(command.tenant_id, key)
        if artifact is None:
            return Result.failure(Failure(code="NOT_FOUND", message="Receipt artifact missing (storage/database inconsistency)"))
        if hashlib.sha256(artifact).hexdigest() != document.sha256:
            return Result.failure(Failure(code="INTEGRITY", message="Receipt artifact checksum mismatch — corrupted document"))
        ext = "pdf" if document.mime == "application/pdf" else "html"
        self._audit.add(
            DocumentAuditEvent.create(
                tenant_id=command.tenant_id,
                event="receipt.downloaded",
                document_id=document.id,
                actor=command.downloaded_by,
            )
        )
        self._uow.commit()
        return Result.success((artifact, document.mime, f"receipt-{document.id[:8]}.{ext}"))
