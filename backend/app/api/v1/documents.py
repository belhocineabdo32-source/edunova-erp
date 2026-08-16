"""ADR-045 T3 — Official Documents API (generic foundation).

Endpoints (document.view/generate/download; finalize reuses generate —
part of the generation workflow):
  GET  /documents                     list
  GET  /documents/{id}                metadata
  GET  /documents/{id}/snapshot       structured historical snapshot
  POST /documents/generate            generic generation (idempotent)
  POST /documents/{id}/finalize       GENERATED → FINAL
  GET  /documents/{id}/download       controlled retrieval (integrity-checked)

No certificate/receipt/attendance/QR endpoints. All tenant-scoped;
final documents are immutable (no update endpoints; artifact no-overwrite
at the storage layer).
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.document_engine.official_document_handlers import (
    DownloadOfficialDocumentCommand,
    DownloadOfficialDocumentHandler,
    FinalizeOfficialDocumentCommand,
    FinalizeOfficialDocumentHandler,
    GenerateOfficialDocumentCommand,
    GenerateOfficialDocumentHandler,
    GetOfficialDocumentHandler,
    ListOfficialDocumentsHandler,
)
from app.db.session import get_db
from app.domains.shared.exceptions import ConflictError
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
from app.schemas.document import (
    DocumentResponse,
    GenerateDocumentRequest,
    SnapshotResponse,
)

router = APIRouter(prefix="/documents", tags=["Documents"])


def _storage(db: Session) -> FilesystemDocumentStorage:
    from app.core.config import settings

    return FilesystemDocumentStorage(settings.DOCUMENT_STORAGE_PATH)


def _repos(db: Session, tenant_id: str):
    return (
        SqlAlchemyOfficialDocumentRepository(db, tenant_id=tenant_id),
        SqlAlchemyOfficialDocumentSnapshotRepository(db, tenant_id=tenant_id),
        SqlAlchemyDocumentAuditRepository(db, tenant_id=tenant_id),
    )


def _to_response(document) -> DocumentResponse:
    return DocumentResponse(
        id=document.id,
        school_id=document.tenant_id,
        document_type=document.document_type,
        source_ref=document.source_ref,
        snapshot_id=document.snapshot_id,
        artifact_storage_key=document.artifact_storage_key,
        sha256=document.sha256,
        mime=document.mime,
        size=document.size,
        lifecycle=document.lifecycle,
        retention_class=document.retention_class,
        retention_policy_ref=document.retention_policy_ref,
        replaces_document_id=document.replaces_document_id,
        generated_at=document.generated_at,
        generated_by=document.generated_by,
        finalized_at=document.finalized_at,
        finalized_by=document.finalized_by,
        created_at=document.created_at,
    )


def _to_snapshot(snapshot) -> SnapshotResponse:
    return SnapshotResponse(
        id=snapshot.id,
        school_id=snapshot.tenant_id,
        document_id=snapshot.document_id,
        template_id=snapshot.template_id,
        template_version=snapshot.template_version,
        template_definition=snapshot.template_definition,
        locale=snapshot.locale,
        asset_versions=json.loads(snapshot.asset_versions),
        parameters=json.loads(snapshot.parameters),
        source_context=json.loads(snapshot.source_context),
        rendering_metadata=json.loads(snapshot.rendering_metadata),
        generated_at=snapshot.generated_at,
    )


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


def _actor(current_user) -> str | None:
    user_id = getattr(current_user, "user_id", None)
    return str(user_id) if user_id is not None else None


def _run(handler, command):
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe(db: Session, document_id: str, tenant_id: str) -> None:
    documents, _, _ = _repos(db, tenant_id)
    if documents.get_by_id(document_id) is not None:
        return
    probe = SqlAlchemyOfficialDocumentRepository(db)
    if probe.get_by_id(document_id) is not None:
        raise ForbiddenHTTP("You do not have access to this document")
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Official document not found")


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    current_user=Depends(require_permission("document.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    documents, _, _ = _repos(db, tenant_id)
    return [_to_response(d) for d in ListOfficialDocumentsHandler(documents).handle(tenant_id)]


@router.post("/generate", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def generate_document(
    data: GenerateDocumentRequest,
    current_user=Depends(require_permission("document.generate")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    documents, snapshots, audit = _repos(db, tenant_id)
    versions = SqlAlchemyTemplateVersionRepository(db, tenant_id=tenant_id)
    definitions = SqlAlchemyTemplateDefinitionRepository(db, tenant_id=tenant_id)
    requests = SqlAlchemyGenerationRequestRepository(db, tenant_id=tenant_id)
    result = GenerateOfficialDocumentHandler(
        documents, snapshots, versions, definitions, requests, audit,
        _storage(db), SessionUnitOfWork(db), db,
    ).handle(
        GenerateOfficialDocumentCommand(
            tenant_id=tenant_id,
            template_id=data.template_id,
            template_version=data.template_version,
            locale=data.locale,
            data_source_code=data.data_source_code,
            parameters=data.parameters,
            source_ref=data.source_ref,
            idempotency_key=data.idempotency_key,
            retention_class=data.retention_class,
            retention_policy_ref=data.retention_policy_ref,
            replaces_document_id=data.replaces_document_id,
            created_by=_actor(current_user),
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_response(result.unwrap())


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    current_user=Depends(require_permission("document.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe(db, document_id, tenant_id)
    documents, _, _ = _repos(db, tenant_id)
    result = GetOfficialDocumentHandler(documents).handle(tenant_id, document_id)
    if result.is_failure:
        raise _fail(result)
    return _to_response(result.unwrap())


@router.get("/{document_id}/snapshot", response_model=SnapshotResponse)
def get_document_snapshot(
    document_id: str,
    current_user=Depends(require_permission("document.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe(db, document_id, tenant_id)
    _, snapshots, _ = _repos(db, tenant_id)
    snapshot = snapshots.get_by_document(tenant_id, document_id)
    if snapshot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Snapshot not found")
    return _to_snapshot(snapshot)


@router.post("/{document_id}/finalize", response_model=DocumentResponse)
def finalize_document(
    document_id: str,
    current_user=Depends(require_permission("document.generate")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe(db, document_id, tenant_id)
    documents, _, audit = _repos(db, tenant_id)
    result = FinalizeOfficialDocumentHandler(
        documents, audit, SessionUnitOfWork(db),
    ).handle(
        FinalizeOfficialDocumentCommand(
            tenant_id=tenant_id,
            document_id=document_id,
            finalized_by=_actor(current_user),
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_response(result.unwrap())


@router.get("/{document_id}/download")
def download_document(
    document_id: str,
    current_user=Depends(require_permission("document.download")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe(db, document_id, tenant_id)
    documents, _, audit = _repos(db, tenant_id)
    result = DownloadOfficialDocumentHandler(
        documents, audit, _storage(db), SessionUnitOfWork(db),
    ).handle(
        DownloadOfficialDocumentCommand(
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
