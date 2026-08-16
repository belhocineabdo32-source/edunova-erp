"""ADR-045 T4 — Certificate handlers part 2: issuance.

Pipeline (mirrors T5/T3 patterns):
  config + active policy
    → deterministic eligibility evaluation (authoritative data)
    → duplicate prevention (one active certificate per identity:
      tenant + achievement context + context_ref)
    → optional certificate number (controlled per-tenant sequence; Q9)
    → payload (achievement context + subject + level details)
    → T1 render → immutable artifact (T0)
    → T3 snapshot (policy content + eligibility config + template
      version/definition + locale + parameters + source context)
    → T3 OfficialDocument (document_type='certificate') + audit
    → Certificate record DRAFT → ISSUED (issue transition) →
      REVOKED (revoke) → reissue creates a NEW identity (original
      preserved; never deleted/overwritten).

Idempotency: issuance identity = achievement context + context_ref
(per tenant). Repeated submission of the same operation returns the
existing DRAFT/ISSUED certificate or an explicit CONFLICT per lifecycle
rules — never two certificates accidentally. The T0 GenerationRequest
foundation guards the pipeline itself (PENDING/FAILED→retry).
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import datetime

from app.application.document_engine.certificate_eligibility import (
    EligibilityRequest,
    evaluate_eligibility,
)
from app.application.document_engine.certificate_handlers import ACHIEVEMENT_CONTEXTS
from app.application.document_engine.data_sources import resolve_data_source
from app.application.document_engine.rendering import (
    render_html_to_pdf,
    render_template_html,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.document_engine.entities.certificate import (
    Certificate,
    CertificateAuditEvent,
)
from app.domains.document_engine.entities.generation_request import (
    COMPLETED,
    GenerationRequest,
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
    SqlAlchemyTemplateVersionRepository,
)


# --------------------------------------------------------------------------
# Draft creation (evaluates eligibility; produces DRAFT + snapshot +
# immutable document + artifact)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class CreateCertificateDraftCommand:
    tenant_id: str
    achievement_context_type: str
    context_ref: str
    student_id: str | None = None
    administrative_approval: bool = False
    idempotency_key: str | None = None
    created_by: str | None = None


class CreateCertificateDraftHandler:
    def __init__(
        self,
        configs: SqlAlchemyCertificateConfigRepository,
        policies: SqlAlchemyCompletionPolicyRepository,
        certificates: SqlAlchemyCertificateRepository,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
        documents: SqlAlchemyOfficialDocumentRepository,
        snapshots: SqlAlchemyOfficialDocumentSnapshotRepository,
        generation_requests: SqlAlchemyGenerationRequestRepository,
        audit: SqlAlchemyDocumentAuditRepository,
        cert_audit: SqlAlchemyCertificateAuditRepository,
        storage: DocumentStorage,
        uow: UnitOfWork,
        session,
    ) -> None:
        self._configs = configs
        self._policies = policies
        self._certificates = certificates
        self._versions = versions
        self._definitions = definitions
        self._documents = documents
        self._snapshots = snapshots
        self._generation_requests = generation_requests
        self._audit = audit
        self._cert_audit = cert_audit
        self._storage = storage
        self._uow = uow
        self._session = session

    def _fail_request(self, request) -> None:
        if request is None:
            return
        current = self._generation_requests.get_by_key(
            request.tenant_id, request.idempotency_key.value,
        )
        if current is not None and current.status == "PENDING":
            current.mark_failed()
            self._generation_requests.update(current)
            self._uow.commit()

    def handle(self, command: CreateCertificateDraftCommand) -> Result[Certificate, Failure]:
        if command.achievement_context_type not in ACHIEVEMENT_CONTEXTS:
            return Result.failure(Failure(code="VALIDATION", message="Unsupported achievement context"))

        # pipeline idempotency guard (T0 foundation)
        idem_key = command.idempotency_key or f"certificate:create:{command.tenant_id}:{command.achievement_context_type}:{command.context_ref}"
        existing_request = self._generation_requests.get_by_key(command.tenant_id, idem_key)
        if existing_request is not None and existing_request.status == COMPLETED:
            if existing_request.result_ref:
                cert = self._certificates.get_by_id(existing_request.result_ref)
                if cert is not None:
                    return Result.success(cert)
        request = None
        if existing_request is None:
            request = GenerationRequest.create(
                tenant_id=command.tenant_id,
                idempotency_key=idem_key,
                operation_type="certificate.issue",
            )
            self._generation_requests.add(request)
        elif existing_request.status == "PENDING":
            return Result.failure(Failure(code="CONFLICT", message="A certificate issuance request with this identity is already in flight"))
        else:
            existing_request.retry()
            request = existing_request
            self._generation_requests.update(request)

        try:
            # identity-level duplicate prevention: one active certificate
            # per (tenant, achievement context, context_ref). Reissue is the
            # only path after REVOKED.
            active = self._certificates.get_active_by_context(
                command.tenant_id, command.achievement_context_type, command.context_ref,
            )
            if active is not None:
                self._fail_request(request)
                return Result.failure(
                    Failure(
                        code="CONFLICT",
                        message=(
                            "An active certificate already exists for this achievement "
                            "context — revoke it first or use reissue"
                        ),
                    )
                )

            config = self._configs.get_by_tenant(command.tenant_id)
            if config is None:
                self._fail_request(request)
                return Result.failure(Failure(code="VALIDATION", message="Certificate configuration is not set"))
            policy = (
                self._policies.get_by_id(config.active_policy_id)
                if config.active_policy_id else None
            )
            if policy is None:
                self._fail_request(request)
                return Result.failure(Failure(code="VALIDATION", message="No active completion policy configured"))

            # deterministic eligibility evaluation
            eligibility = evaluate_eligibility(
                self._session,
                EligibilityRequest(
                    tenant_id=command.tenant_id,
                    achievement_context_type=command.achievement_context_type,
                    context_ref=command.context_ref,
                    student_id=command.student_id,
                    administrative_approval=command.administrative_approval,
                ),
                policy,
                config,
            )
            if not eligibility.eligible:
                self._fail_request(request)
                return Result.failure(
                    Failure(
                        code="NOT_ELIGIBLE",
                        message="Achievement context is not eligible under the active completion policy",
                    )
                )

            version = self._versions.get_by_number(config.template_id, config.template_version)
            if version is None or version.tenant_id != command.tenant_id:
                self._fail_request(request)
                return Result.failure(Failure(code="VALIDATION", message="Certificate template version not found in tenant"))
            definition = self._definitions.get_by_id(version.definition_id) if version.definition_id else None
            if definition is None:
                self._fail_request(request)
                return Result.failure(Failure(code="VALIDATION", message="Certificate template version has no definition"))

            # optional certificate number (Q9 — controlled per-tenant sequence)
            certificate_number = config.issue_number()
            if certificate_number is not None:
                self._configs.update(config)

            # authoritative achievement-context data (typed builtin source;
            # the certificate number is a document-engine concept and is
            # injected AFTER resolve — never a source parameter)
            payload = resolve_data_source(
                command.tenant_id, self._session,
                "certificate.achievement_context",
                {
                    "achievement_context_type": command.achievement_context_type,
                    "context_ref": command.context_ref,
                    "student_id": command.student_id,
                },
            )
            payload["certificate_number"] = certificate_number
            payload["issued_at"] = datetime.now()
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
            document_id = str(uuid.uuid4())
            storage_key = StorageKey(
                command.tenant_id, datetime.now().year, "certificate", document_id,
            )
            self._storage.store(
                tenant_id=command.tenant_id,
                storage_key=storage_key,
                content=artifact,
                mime=mime,
            )
            document = OfficialDocument.create(
                tenant_id=command.tenant_id,
                document_type="certificate",
                source_ref=command.context_ref,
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
                parameters={
                    "achievement_context_type": command.achievement_context_type,
                    "context_ref": command.context_ref,
                    "student_id": command.student_id,
                    "certificate_number": certificate_number,
                    "administrative_approval": command.administrative_approval,
                },
                source_context={
                    "source_ref": command.context_ref,
                    "data_source_code": "certificate.achievement_context",
                    "document_type": "certificate",
                    "policy_id": policy.id,
                    "policy_content": json.loads(policy.criteria),
                    "eligible_level_ids": config.eligible_levels(),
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

            certificate = Certificate.create(
                tenant_id=command.tenant_id,
                achievement_context_type=command.achievement_context_type,
                context_ref=command.context_ref,
                student_id=command.student_id,
                policy_id=policy.id,
                policy_snapshot={
                    "policy_id": policy.id,
                    "policy_code": policy.code,
                    "policy_version": policy.version,
                    "criteria": json.loads(policy.criteria),
                    "eligible_level_ids": config.eligible_levels(),
                },
                eligibility_evaluation=eligibility.to_dict(),
                certificate_number=certificate_number,
            )
            certificate.official_document_id = document.id
            certificate.snapshot_id = snapshot.id
            self._certificates.add(certificate)
            self._cert_audit.add(
                CertificateAuditEvent.create(
                    tenant_id=command.tenant_id,
                    event="certificate.created",
                    certificate_id=certificate.id,
                    actor=command.created_by,
                    details={
                        "achievement_context_type": command.achievement_context_type,
                        "context_ref": command.context_ref,
                        "certificate_number": certificate_number,
                    },
                )
            )
            self._audit.add(
                DocumentAuditEvent.create(
                    tenant_id=command.tenant_id,
                    event="certificate.generated",
                    document_id=document.id,
                    actor=command.created_by,
                    details={
                        "certificate_id": certificate.id,
                        "template_version": config.template_version,
                        "locale": effective_locale,
                        "mime": mime,
                        "size": len(artifact),
                    },
                )
            )
            self._uow.commit()
            completed = self._generation_requests.get_by_key(command.tenant_id, idem_key)
            if completed is not None and completed.status == "PENDING":
                completed.mark_completed(certificate.id)
                self._generation_requests.update(completed)
                self._uow.commit()
            return Result.success(certificate)
        except (InvalidBindingError, InvalidDataSourceDefinitionError, ValueError) as exc:
            self._fail_request(request)
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        except Exception as exc:  # pragma: no cover - defensive
            self._fail_request(request)
            return Result.failure(Failure(code="INTERNAL", message=str(exc)))


# --------------------------------------------------------------------------
# Lifecycle transitions
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class IssueCertificateCommand:
    tenant_id: str
    certificate_id: str
    issued_by: str | None = None


class IssueCertificateHandler:
    """DRAFT → ISSUED (the certificate becomes official)."""

    def __init__(
        self,
        certificates: SqlAlchemyCertificateRepository,
        cert_audit: SqlAlchemyCertificateAuditRepository,
        uow: UnitOfWork,
    ) -> None:
        self._certificates = certificates
        self._cert_audit = cert_audit
        self._uow = uow

    def handle(self, command: IssueCertificateCommand) -> Result[Certificate, Failure]:
        certificate = self._certificates.get_by_id(command.certificate_id)
        if certificate is None or certificate.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Certificate not found in tenant"))
        try:
            certificate.issue(issued_by=command.issued_by)
        except ValueError as exc:
            return Result.failure(Failure(code="CONFLICT", message=str(exc)))
        self._certificates.update(certificate)
        self._cert_audit.add(
            CertificateAuditEvent.create(
                tenant_id=command.tenant_id,
                event="certificate.issued",
                certificate_id=certificate.id,
                actor=command.issued_by,
                details={"certificate_number": certificate.certificate_number},
            )
        )
        self._uow.commit()
        return Result.success(certificate)


@dataclass(frozen=True)
class RevokeCertificateCommand:
    tenant_id: str
    certificate_id: str
    revoked_by: str | None = None


class RevokeCertificateHandler:
    """ISSUED → REVOKED. The original certificate, its snapshot, its
    artifact and its audit remain preserved — never deleted."""

    def __init__(
        self,
        certificates: SqlAlchemyCertificateRepository,
        cert_audit: SqlAlchemyCertificateAuditRepository,
        uow: UnitOfWork,
    ) -> None:
        self._certificates = certificates
        self._cert_audit = cert_audit
        self._uow = uow

    def handle(self, command: RevokeCertificateCommand) -> Result[Certificate, Failure]:
        certificate = self._certificates.get_by_id(command.certificate_id)
        if certificate is None or certificate.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Certificate not found in tenant"))
        try:
            certificate.revoke(revoked_by=command.revoked_by)
        except ValueError as exc:
            return Result.failure(Failure(code="CONFLICT", message=str(exc)))
        self._certificates.update(certificate)
        self._cert_audit.add(
            CertificateAuditEvent.create(
                tenant_id=command.tenant_id,
                event="certificate.revoked",
                certificate_id=certificate.id,
                actor=command.revoked_by,
                details={"certificate_number": certificate.certificate_number},
            )
        )
        self._uow.commit()
        return Result.success(certificate)


@dataclass(frozen=True)
class ReissueCertificateCommand:
    tenant_id: str
    certificate_id: str
    created_by: str | None = None


class ReissueCertificateHandler:
    """Original (ISSUED) → REVOKED/SUPERSEDED + NEW certificate identity
    (DRAFT) referencing the original. The original's snapshot, artifact,
    numbering and audit remain preserved; it is never overwritten."""

    def __init__(
        self,
        certificates: SqlAlchemyCertificateRepository,
        cert_audit: SqlAlchemyCertificateAuditRepository,
        uow: UnitOfWork,
        draft_handler: CreateCertificateDraftHandler,
    ) -> None:
        self._certificates = certificates
        self._cert_audit = cert_audit
        self._uow = uow
        self._draft_handler = draft_handler

    def handle(self, command: ReissueCertificateCommand) -> Result[Certificate, Failure]:
        original = self._certificates.get_by_id(command.certificate_id)
        if original is None or original.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Certificate not found in tenant"))
        if original.lifecycle == "DRAFT":
            return Result.failure(Failure(code="CONFLICT", message="Draft certificates cannot be reissued — issue first"))
        if original.lifecycle == "REVOKED":
            if original.reissued_to_id is not None:
                return Result.failure(Failure(code="CONFLICT", message="Certificate is already revoked and reissued — a replacement exists"))
            # already revoked (revoke → reissue sequence); no new revoke needed
        else:
            try:
                original.revoke(revoked_by=command.created_by)
            except ValueError as exc:
                return Result.failure(Failure(code="CONFLICT", message=str(exc)))
            self._certificates.update(original)
            self._cert_audit.add(
                CertificateAuditEvent.create(
                    tenant_id=command.tenant_id,
                    event="certificate.revoked",
                    certificate_id=original.id,
                    actor=command.created_by,
                    details={
                        "certificate_number": original.certificate_number,
                        "reason": "superseded by reissue",
                    },
                )
            )
        # the replacement is a NEW identity (reissue chain)
        replacement = self._draft_handler.handle(
            CreateCertificateDraftCommand(
                tenant_id=command.tenant_id,
                achievement_context_type=original.achievement_context_type,
                context_ref=original.context_ref,
                student_id=original.student_id,
                administrative_approval=True,
                idempotency_key=f"certificate:reissue:{command.certificate_id}",
                created_by=command.created_by,
            )
        )
        if replacement.is_failure:
            return replacement
        new_cert = replacement.unwrap()
        # the replacement is a NEW identity chained to the original
        new_cert.reissued_from_id = original.id
        new_cert._increment_version()
        self._certificates.update(new_cert)
        original.attach_replacement(new_cert.id)
        self._certificates.update(original)
        self._cert_audit.add(
            CertificateAuditEvent.create(
                tenant_id=command.tenant_id,
                event="certificate.reissued",
                certificate_id=new_cert.id,
                actor=command.created_by,
                details={"original_certificate_id": original.id},
            )
        )
        self._uow.commit()
        return Result.success(new_cert)


# --------------------------------------------------------------------------
# Listing / retrieval / download
# --------------------------------------------------------------------------

class ListCertificatesHandler:
    def __init__(self, certificates: SqlAlchemyCertificateRepository) -> None:
        self._certificates = certificates

    def handle(self, tenant_id: str) -> list[Certificate]:
        return self._certificates.list_by_tenant(tenant_id)


class GetCertificateHandler:
    def __init__(self, certificates: SqlAlchemyCertificateRepository) -> None:
        self._certificates = certificates

    def handle(
        self, tenant_id: str, certificate_id: str,
    ) -> Result[Certificate, Failure]:
        certificate = self._certificates.get_by_id(certificate_id)
        if certificate is None or certificate.tenant_id != tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Certificate not found in tenant"))
        return Result.success(certificate)


@dataclass(frozen=True)
class DownloadCertificateCommand:
    tenant_id: str
    certificate_id: str
    downloaded_by: str | None = None


class DownloadCertificateHandler:
    """Controlled download of the certificate artifact via its immutable
    T3 OfficialDocument (SHA-256 verification)."""

    def __init__(
        self,
        certificates: SqlAlchemyCertificateRepository,
        documents: SqlAlchemyOfficialDocumentRepository,
        audit: SqlAlchemyDocumentAuditRepository,
        storage: DocumentStorage,
        uow: UnitOfWork,
    ) -> None:
        self._certificates = certificates
        self._documents = documents
        self._audit = audit
        self._storage = storage
        self._uow = uow

    def handle(
        self, command: DownloadCertificateCommand,
    ) -> Result[tuple[bytes, str, str], Failure]:
        certificate = self._certificates.get_by_id(command.certificate_id)
        if certificate is None or certificate.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Certificate not found in tenant"))
        if certificate.lifecycle == "DRAFT":
            return Result.failure(Failure(code="CONFLICT", message="Draft certificates cannot be downloaded — issue first"))
        if not certificate.official_document_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Certificate has no official document"))
        document = self._documents.get_by_id(certificate.official_document_id)
        if document is None or document.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Certificate official document not found in tenant"))
        try:
            key = StorageKey.parse(document.artifact_storage_key)
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        artifact = self._storage.retrieve(command.tenant_id, key)
        if artifact is None:
            return Result.failure(Failure(code="NOT_FOUND", message="Certificate artifact missing (storage/database inconsistency)"))
        if hashlib.sha256(artifact).hexdigest() != document.sha256:
            return Result.failure(Failure(code="INTEGRITY", message="Certificate artifact checksum mismatch — corrupted document"))
        ext = "pdf" if document.mime == "application/pdf" else "html"
        self._audit.add(
            DocumentAuditEvent.create(
                tenant_id=command.tenant_id,
                event="certificate.downloaded",
                document_id=document.id,
                actor=command.downloaded_by,
            )
        )
        self._uow.commit()
        return Result.success((artifact, document.mime, f"certificate-{certificate.id[:8]}.{ext}"))
