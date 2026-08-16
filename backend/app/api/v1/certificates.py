"""ADR-045 T4 — Certificates / Attestations API.

Endpoints (certificate.view/issue/revoke/reissue/download — Q4: Issuer !=
Template Manager; template management stays under template.*):
  GET  /certificates/config                current certificate config
  PUT  /certificates/config                configure template + optional
                                           numbering + eligible Levels + policy
  GET  /certificates/policies              list completion policies
  POST /certificates/policies              create completion policy (schema)
  POST /certificates/eligibility           deterministic eligibility evaluation
  POST /certificates/issue                 create certificate DRAFT (eligibility
                                           gate; snapshot + immutable document)
  POST /certificates/{id}/issue            DRAFT -> ISSUED
  POST /certificates/{id}/revoke           ISSUED -> REVOKED (preserved)
  POST /certificates/{id}/reissue          new identity; original preserved
  GET  /certificates                       list certificates
  GET  /certificates/{id}                  certificate metadata
  GET  /certificates/{id}/download         controlled integrity-checked download

Boundaries: no QR (T7), no attendance (T6), no payroll, no Finance
mutation (BR-FIN-035 preserved).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.document_engine.certificate_handlers import (
    ConfigureCertificatesCommand,
    ConfigureCertificatesHandler,
    CreatePolicyCommand,
    CreatePolicyHandler,
    EvaluateEligibilityCommand,
    EvaluateEligibilityHandler,
    GetCertificateConfigHandler,
    ListPoliciesHandler,
)
from app.application.document_engine.certificate_issuance_handlers import (
    CreateCertificateDraftCommand,
    CreateCertificateDraftHandler,
    DownloadCertificateCommand,
    DownloadCertificateHandler,
    GetCertificateHandler,
    IssueCertificateCommand,
    IssueCertificateHandler,
    ListCertificatesHandler,
    ReissueCertificateCommand,
    ReissueCertificateHandler,
    RevokeCertificateCommand,
    RevokeCertificateHandler,
)
from app.db.session import get_db
from app.domains.shared.exceptions import ConflictError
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
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.infrastructure.storage import FilesystemDocumentStorage
from app.schemas.certificate import (
    CertificateConfigPayload,
    CompletionPolicyPayload,
    EligibilityPayload,
    IssuePayload,
)

router = APIRouter(prefix="/certificates", tags=["Certificates"])


def _storage(db: Session) -> FilesystemDocumentStorage:
    from app.core.config import settings

    return FilesystemDocumentStorage(settings.DOCUMENT_STORAGE_PATH)


def _actor(current_user) -> str | None:
    user_id = getattr(current_user, "user_id", None)
    return str(user_id) if user_id is not None else None


def _fail(result) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (error.message if error is not None else "Operation failed") or "Operation failed"
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "CONFLICT":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "NOT_ELIGIBLE":
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)
    if code in ("VALIDATION", "INTEGRITY"):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


def _run(handler, command):
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe_certificate(db: Session, certificate_id: str, tenant_id: str) -> None:
    certificates = SqlAlchemyCertificateRepository(db, tenant_id=tenant_id)
    if certificates.get_by_id(certificate_id) is not None:
        return
    probe = SqlAlchemyCertificateRepository(db)
    other = probe.get_by_id(certificate_id)
    if other is not None:
        raise ForbiddenHTTP("You do not have access to this certificate")
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate not found")


def _to_policy(policy) -> dict:
    return {
        "id": policy.id,
        "code": policy.code,
        "name": policy.name,
        "criteria": policy.criteria_list(),
        "is_active": policy.is_active,
        "version": policy.version,
        "created_at": policy.created_at,
        "updated_at": policy.updated_at,
    }


def _to_certificate(certificate) -> dict:
    return {
        "id": certificate.id,
        "school_id": certificate.tenant_id,
        "achievement_context_type": certificate.achievement_context_type,
        "context_ref": certificate.context_ref,
        "student_id": certificate.student_id,
        "policy_id": certificate.policy_id,
        "certificate_number": certificate.certificate_number,
        "lifecycle": certificate.lifecycle,
        "official_document_id": certificate.official_document_id,
        "snapshot_id": certificate.snapshot_id,
        "reissued_from_id": certificate.reissued_from_id,
        "reissued_to_id": certificate.reissued_to_id,
        "issued_at": certificate.issued_at,
        "issued_by": certificate.issued_by,
        "revoked_at": certificate.revoked_at,
        "revoked_by": certificate.revoked_by,
        "created_at": certificate.created_at,
        "updated_at": certificate.updated_at,
    }


# --------------------------------------------------------------------------
# Configuration (template + locale + optional numbering + eligible Levels)
# --------------------------------------------------------------------------

@router.get("/config")
def get_config(
    current_user=Depends(require_permission("certificate.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    config = GetCertificateConfigHandler(
        SqlAlchemyCertificateConfigRepository(db, tenant_id=tenant_id),
    ).handle(tenant_id)
    if config is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate configuration not set")
    return {
        "id": config.id,
        "school_id": config.tenant_id,
        "template_id": config.template_id,
        "template_version": config.template_version,
        "locale": config.locale,
        "numbering_enabled": config.numbering_enabled,
        "numbering_prefix": config.numbering_prefix,
        "next_sequence": config.next_sequence,
        "eligible_level_ids": config.eligible_levels(),
        "active_policy_id": config.active_policy_id,
    }


@router.put("/config")
def configure_certificates(
    data: CertificateConfigPayload,
    current_user=Depends(require_permission("certificate.issue")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    config = _run(
        ConfigureCertificatesHandler(
            SqlAlchemyCertificateConfigRepository(db, tenant_id=tenant_id),
            SqlAlchemyTemplateVersionRepository(db, tenant_id=tenant_id),
            SqlAlchemyCompletionPolicyRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
        ),
        ConfigureCertificatesCommand(
            tenant_id=tenant_id,
            template_id=data.template_id,
            template_version=data.template_version,
            locale=data.locale,
            numbering_enabled=data.numbering_enabled,
            numbering_prefix=data.numbering_prefix,
            eligible_level_ids=data.eligible_level_ids,
            active_policy_id=data.active_policy_id,
        ),
    )
    return {
        "id": config.id,
        "school_id": config.tenant_id,
        "template_id": config.template_id,
        "template_version": config.template_version,
        "locale": config.locale,
        "numbering_enabled": config.numbering_enabled,
        "numbering_prefix": config.numbering_prefix,
        "next_sequence": config.next_sequence,
        "eligible_level_ids": config.eligible_levels(),
        "active_policy_id": config.active_policy_id,
    }


# --------------------------------------------------------------------------
# Completion policies (school-configurable criteria)
# --------------------------------------------------------------------------

@router.get("/policies")
def list_policies(
    current_user=Depends(require_permission("certificate.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    policies = ListPoliciesHandler(
        SqlAlchemyCompletionPolicyRepository(db, tenant_id=tenant_id),
    ).handle(tenant_id)
    return [_to_policy(p) for p in policies]


@router.post("/policies", status_code=status.HTTP_201_CREATED)
def create_policy(
    data: CompletionPolicyPayload,
    current_user=Depends(require_permission("certificate.issue")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    policy = _run(
        CreatePolicyHandler(
            SqlAlchemyCompletionPolicyRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
        ),
        CreatePolicyCommand(
            tenant_id=tenant_id,
            code=data.code,
            name=data.name,
            criteria=data.criteria,
            is_active=data.is_active,
        ),
    )
    return _to_policy(policy)


# --------------------------------------------------------------------------
# Eligibility evaluation (deterministic; no issuance side effects)
# --------------------------------------------------------------------------

@router.post("/eligibility")
def evaluate_eligibility(
    data: EligibilityPayload,
    current_user=Depends(require_permission("certificate.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    result = EvaluateEligibilityHandler(
        SqlAlchemyCertificateConfigRepository(db, tenant_id=tenant_id),
        SqlAlchemyCompletionPolicyRepository(db, tenant_id=tenant_id),
    ).handle(
        EvaluateEligibilityCommand(
            tenant_id=tenant_id,
            achievement_context_type=data.achievement_context_type,
            context_ref=data.context_ref,
            student_id=data.student_id,
            administrative_approval=data.administrative_approval,
        ),
        db,
    )
    if result.is_failure:
        raise _fail(result)
    return result.unwrap().to_dict()


# --------------------------------------------------------------------------
# Issuance / lifecycle
# --------------------------------------------------------------------------

def _build_draft_handler(db: Session, tenant_id: str):
    return CreateCertificateDraftHandler(
        SqlAlchemyCertificateConfigRepository(db, tenant_id=tenant_id),
        SqlAlchemyCompletionPolicyRepository(db, tenant_id=tenant_id),
        SqlAlchemyCertificateRepository(db, tenant_id=tenant_id),
        SqlAlchemyTemplateVersionRepository(db, tenant_id=tenant_id),
        SqlAlchemyTemplateDefinitionRepository(db, tenant_id=tenant_id),
        SqlAlchemyOfficialDocumentRepository(db, tenant_id=tenant_id),
        SqlAlchemyOfficialDocumentSnapshotRepository(db, tenant_id=tenant_id),
        SqlAlchemyGenerationRequestRepository(db, tenant_id=tenant_id),
        SqlAlchemyDocumentAuditRepository(db, tenant_id=tenant_id),
        SqlAlchemyCertificateAuditRepository(db, tenant_id=tenant_id),
        _storage(db),
        SessionUnitOfWork(db),
        db,
    )


@router.post("/issue", status_code=status.HTTP_201_CREATED)
def create_certificate_draft(
    data: IssuePayload,
    current_user=Depends(require_permission("certificate.issue")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    result = _build_draft_handler(db, tenant_id).handle(
        CreateCertificateDraftCommand(
            tenant_id=tenant_id,
            achievement_context_type=data.achievement_context_type,
            context_ref=data.context_ref,
            student_id=data.student_id,
            administrative_approval=data.administrative_approval,
            idempotency_key=data.idempotency_key,
            created_by=_actor(current_user),
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_certificate(result.unwrap())


@router.post("/{certificate_id}/issue")
def issue_certificate(
    certificate_id: str,
    current_user=Depends(require_permission("certificate.issue")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_certificate(db, certificate_id, tenant_id)
    certificate = _run(
        IssueCertificateHandler(
            SqlAlchemyCertificateRepository(db, tenant_id=tenant_id),
            SqlAlchemyCertificateAuditRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
        ),
        IssueCertificateCommand(
            tenant_id=tenant_id,
            certificate_id=certificate_id,
            issued_by=_actor(current_user),
        ),
    )
    return _to_certificate(certificate)


@router.post("/{certificate_id}/revoke")
def revoke_certificate(
    certificate_id: str,
    current_user=Depends(require_permission("certificate.revoke")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_certificate(db, certificate_id, tenant_id)
    certificate = _run(
        RevokeCertificateHandler(
            SqlAlchemyCertificateRepository(db, tenant_id=tenant_id),
            SqlAlchemyCertificateAuditRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
        ),
        RevokeCertificateCommand(
            tenant_id=tenant_id,
            certificate_id=certificate_id,
            revoked_by=_actor(current_user),
        ),
    )
    return _to_certificate(certificate)


@router.post("/{certificate_id}/reissue")
def reissue_certificate(
    certificate_id: str,
    current_user=Depends(require_permission("certificate.reissue")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_certificate(db, certificate_id, tenant_id)
    result = ReissueCertificateHandler(
        SqlAlchemyCertificateRepository(db, tenant_id=tenant_id),
        SqlAlchemyCertificateAuditRepository(db, tenant_id=tenant_id),
        SessionUnitOfWork(db),
        _build_draft_handler(db, tenant_id),
    ).handle(
        ReissueCertificateCommand(
            tenant_id=tenant_id,
            certificate_id=certificate_id,
            created_by=_actor(current_user),
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_certificate(result.unwrap())


# --------------------------------------------------------------------------
# Listing / retrieval / download
# --------------------------------------------------------------------------

@router.get("")
def list_certificates(
    current_user=Depends(require_permission("certificate.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    certificates = ListCertificatesHandler(
        SqlAlchemyCertificateRepository(db, tenant_id=tenant_id),
    ).handle(tenant_id)
    return [_to_certificate(c) for c in certificates]


@router.get("/{certificate_id}")
def get_certificate(
    certificate_id: str,
    current_user=Depends(require_permission("certificate.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_certificate(db, certificate_id, tenant_id)
    result = GetCertificateHandler(
        SqlAlchemyCertificateRepository(db, tenant_id=tenant_id),
    ).handle(tenant_id, certificate_id)
    if result.is_failure:
        raise _fail(result)
    return _to_certificate(result.unwrap())


@router.get("/{certificate_id}/download")
def download_certificate(
    certificate_id: str,
    current_user=Depends(require_permission("certificate.download")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_certificate(db, certificate_id, tenant_id)
    result = DownloadCertificateHandler(
        SqlAlchemyCertificateRepository(db, tenant_id=tenant_id),
        SqlAlchemyOfficialDocumentRepository(db, tenant_id=tenant_id),
        SqlAlchemyDocumentAuditRepository(db, tenant_id=tenant_id),
        _storage(db),
        SessionUnitOfWork(db),
    ).handle(
        DownloadCertificateCommand(
            tenant_id=tenant_id,
            certificate_id=certificate_id,
            downloaded_by=_actor(current_user),
        )
    )
    if result.is_failure:
        raise _fail(result)
    artifact, mime, filename = result.unwrap()
    return Response(
        content=artifact,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(artifact)),
        },
    )
