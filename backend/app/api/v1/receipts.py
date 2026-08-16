"""ADR-045 T5 — Payment Receipts API.

Endpoints (receipt.view/generate/download; print reuses receipt.download —
manual browser action, documented):
  GET  /receipts/config            current receipt configuration
  PUT  /receipts/config            configure template + optional numbering
  POST /receipts/generate          generate (idempotent, per payment)
  GET  /receipts                   list receipts
  GET  /receipts/{id}              receipt metadata
  GET  /receipts/{id}/download     controlled integrity-checked download

BR-FIN-035: Finance is never mutated — receipts are downstream
representations of recorded/confirmed Finance payments.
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
from app.application.document_engine.receipt_handlers import (
    ConfigureReceiptCommand,
    ConfigureReceiptHandler,
    DownloadReceiptCommand,
    DownloadReceiptHandler,
    GenerateReceiptCommand,
    GenerateReceiptHandler,
    GetReceiptConfigHandler,
    GetReceiptHandler,
    ListReceiptsHandler,
)
from app.db.session import get_db
from app.domains.shared.exceptions import ConflictError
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
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.infrastructure.storage import FilesystemDocumentStorage
from app.schemas.receipt import (
    GenerateReceiptRequest,
    ReceiptConfigRequest,
    ReceiptConfigResponse,
    ReceiptResponse,
)

router = APIRouter(prefix="/receipts", tags=["Receipts"])


def _storage(db: Session) -> FilesystemDocumentStorage:
    from app.core.config import settings

    return FilesystemDocumentStorage(settings.DOCUMENT_STORAGE_PATH)


def _to_receipt(document) -> ReceiptResponse:
    return ReceiptResponse(
        id=document.id,
        school_id=document.tenant_id,
        document_type=document.document_type,
        source_ref=document.source_ref,
        snapshot_id=document.snapshot_id,
        sha256=document.sha256,
        mime=document.mime,
        size=document.size,
        lifecycle=document.lifecycle,
        generated_at=document.generated_at,
        generated_by=document.generated_by,
        finalized_at=document.finalized_at,
        finalized_by=document.finalized_by,
        created_at=document.created_at,
    )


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


def _probe_receipt(db: Session, document_id: str, tenant_id: str) -> None:
    documents = SqlAlchemyOfficialDocumentRepository(db, tenant_id=tenant_id)
    candidate = documents.get_by_id(document_id)
    if candidate is not None and candidate.document_type == "payment_receipt":
        return
    probe = SqlAlchemyOfficialDocumentRepository(db)
    other = probe.get_by_id(document_id)
    if other is not None and other.document_type == "payment_receipt":
        raise ForbiddenHTTP("You do not have access to this receipt")
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")


@router.get("/config", response_model=ReceiptConfigResponse)
def get_config(
    current_user=Depends(require_permission("receipt.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    config = GetReceiptConfigHandler(
        SqlAlchemyReceiptConfigRepository(db, tenant_id=tenant_id),
    ).handle(tenant_id)
    if config is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt configuration not set")
    return ReceiptConfigResponse(
        id=config.id, school_id=config.tenant_id,
        template_id=config.template_id, template_version=config.template_version,
        locale=config.locale, numbering_enabled=config.numbering_enabled,
        numbering_prefix=config.numbering_prefix, next_sequence=config.next_sequence,
    )


@router.put("/config", response_model=ReceiptConfigResponse)
def configure_receipts(
    data: ReceiptConfigRequest,
    current_user=Depends(require_permission("receipt.generate")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    config = _run(
        ConfigureReceiptHandler(
            SqlAlchemyReceiptConfigRepository(db, tenant_id=tenant_id),
            SqlAlchemyTemplateVersionRepository(db, tenant_id=tenant_id),
            SessionUnitOfWork(db),
        ),
        ConfigureReceiptCommand(
            tenant_id=tenant_id,
            template_id=data.template_id,
            template_version=data.template_version,
            locale=data.locale,
            numbering_enabled=data.numbering_enabled,
            numbering_prefix=data.numbering_prefix,
        ),
    )
    return ReceiptConfigResponse(
        id=config.id, school_id=config.tenant_id,
        template_id=config.template_id, template_version=config.template_version,
        locale=config.locale, numbering_enabled=config.numbering_enabled,
        numbering_prefix=config.numbering_prefix, next_sequence=config.next_sequence,
    )


@router.post("/generate", response_model=ReceiptResponse, status_code=status.HTTP_201_CREATED)
def generate_receipt(
    data: GenerateReceiptRequest,
    current_user=Depends(require_permission("receipt.generate")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    documents = SqlAlchemyOfficialDocumentRepository(db, tenant_id=tenant_id)
    snapshots = SqlAlchemyOfficialDocumentSnapshotRepository(db, tenant_id=tenant_id)
    audit = SqlAlchemyDocumentAuditRepository(db, tenant_id=tenant_id)
    result = GenerateReceiptHandler(
        SqlAlchemyReceiptConfigRepository(db, tenant_id=tenant_id),
        documents, snapshots,
        SqlAlchemyTemplateVersionRepository(db, tenant_id=tenant_id),
        SqlAlchemyTemplateDefinitionRepository(db, tenant_id=tenant_id),
        SqlAlchemyGenerationRequestRepository(db, tenant_id=tenant_id),
        audit, _storage(db), SessionUnitOfWork(db), db,
    ).handle(
        GenerateReceiptCommand(
            tenant_id=tenant_id,
            payment_id=data.payment_id,
            idempotency_key=data.idempotency_key,
            created_by=_actor(current_user),
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_receipt(result.unwrap())


@router.get("", response_model=list[ReceiptResponse])
def list_receipts(
    current_user=Depends(require_permission("receipt.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    documents = SqlAlchemyOfficialDocumentRepository(db, tenant_id=tenant_id)
    return [_to_receipt(r) for r in ListReceiptsHandler(documents).handle(tenant_id)]


@router.get("/{document_id}", response_model=ReceiptResponse)
def get_receipt(
    document_id: str,
    current_user=Depends(require_permission("receipt.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_receipt(db, document_id, tenant_id)
    documents = SqlAlchemyOfficialDocumentRepository(db, tenant_id=tenant_id)
    result = GetReceiptHandler(documents).handle(tenant_id, document_id)
    if result.is_failure:
        raise _fail(result)
    return _to_receipt(result.unwrap())


@router.get("/{document_id}/download")
def download_receipt(
    document_id: str,
    current_user=Depends(require_permission("receipt.download")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_receipt(db, document_id, tenant_id)
    documents = SqlAlchemyOfficialDocumentRepository(db, tenant_id=tenant_id)
    audit = SqlAlchemyDocumentAuditRepository(db, tenant_id=tenant_id)
    result = DownloadReceiptHandler(
        documents, audit, _storage(db), SessionUnitOfWork(db),
    ).handle(
        DownloadReceiptCommand(
            tenant_id=tenant_id,
            document_id=document_id,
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
