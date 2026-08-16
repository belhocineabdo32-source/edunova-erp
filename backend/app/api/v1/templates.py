"""ADR-045 T1 — Templates API (generic Template Management + Preview).

Permission-gated (template.view/create/update/publish/retire — the
ratified fine-grained family; no other permission families exist).
Every endpoint is tenant-scoped. Preview is rendering-only — it NEVER
issues/persists a business document (no certificate/receipt semantics).

Version lifecycle: DRAFT (editable) → PUBLISHED (immutable) → RETIRED.
Published versions cannot be edited in place — substantive changes
create a new version (ADR-044 Q10–Q12).
"""

from __future__ import annotations


from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    require_permission,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.document_engine.rendering.pdf_renderer import (
    render_html_to_pdf,
)
from app.application.document_engine.template_handlers import (
    CreateTemplateCommand,
    CreateTemplateHandler,
    CreateVersionCommand,
    CreateVersionHandler,
    GetTemplateHandler,
    GetVersionHandler,
    ListTemplatesHandler,
    ListVersionsHandler,
    PublishVersionCommand,
    PublishVersionHandler,
    RenderCommand,
    RenderHtmlHandler,
    RetireVersionCommand,
    RetireVersionHandler,
    UpdateTemplateCommand,
    UpdateTemplateHandler,
    UpdateVersionCommand,
    UpdateVersionHandler,
)
from app.application.document_engine.template_dtos import (
    TemplateDTO,
    TemplateVersionDTO,
)
from app.db.session import get_db
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.document_engine.template_repositories import (
    SqlAlchemyTemplateDefinitionRepository,
    SqlAlchemyTemplateRepository,
    SqlAlchemyTemplateVersionRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.schemas.template import (
    PreviewRequest,
    PublishRequest,
    TemplateCreate,
    TemplateResponse,
    TemplateUpdate,
    VersionContent,
    VersionResponse,
    VersionUpdate,
)

router = APIRouter(prefix="/templates", tags=["Templates"])


def _repos(db: Session, tenant_id: str):
    return (
        SqlAlchemyTemplateRepository(db, tenant_id=tenant_id),
        SqlAlchemyTemplateVersionRepository(db, tenant_id=tenant_id),
        SqlAlchemyTemplateDefinitionRepository(db, tenant_id=tenant_id),
    )


def _uow(db: Session) -> SessionUnitOfWork:
    return SessionUnitOfWork(db)


def _to_response(dto: TemplateDTO) -> TemplateResponse:
    return TemplateResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        code=dto.code,
        name=dto.name,
        is_active=dto.is_active,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


def _to_version_response(dto: TemplateVersionDTO) -> VersionResponse:
    definition = None
    if dto.definition is not None:
        definition = {
            "id": dto.definition.id,
            "version_id": dto.definition.version_id,
            "body_html": dto.definition.body_html,
            "allowed_schema": dto.definition.allowed_schema,
            "bindings": dto.definition.bindings,
            "output_capabilities": dto.definition.output_capabilities,
            "asset_refs": dto.definition.asset_refs,
            "localization_variants": dto.definition.localization_variants,
        }
    return VersionResponse(
        id=dto.id,
        school_id=dto.tenant_id,
        template_id=dto.template_id,
        number=dto.number,
        status=dto.status,
        effective_from=dto.effective_from,
        definition_id=dto.definition_id,
        definition=definition,
    )


def _fail(result) -> HTTPException:
    error = result.error_or_none()
    code = error.code if error is not None else "UNKNOWN"
    detail = (error.message if error is not None else "Operation failed") or "Operation failed"
    if code == "NOT_FOUND":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    if code == "CONFLICT":
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if code == "VALIDATION":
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


def _probe_template(db: Session, template_id: str, tenant_id: str) -> None:
    templates, _, _ = _repos(db, tenant_id)
    if templates.get_by_id(template_id) is not None:
        return
    probe = SqlAlchemyTemplateRepository(db)
    if probe.get_by_id(template_id) is not None:
        raise ForbiddenHTTP("You do not have access to this template")
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")


def _probe_version(
    db: Session, template_id: str, number: int, tenant_id: str,
) -> None:
    _, versions, _ = _repos(db, tenant_id)
    if versions.get_by_number(template_id, number) is not None:
        return
    probe = SqlAlchemyTemplateVersionRepository(db)
    if probe.get_by_number(template_id, number) is not None:
        raise ForbiddenHTTP("You do not have access to this template version")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Template version not found"
    )


# ---------------------------------------------------------------------------
# Template CRUD
# ---------------------------------------------------------------------------

@router.get("", response_model=list[TemplateResponse])
def list_templates(
    current_user=Depends(require_permission("template.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    templates, _, _ = _repos(db, tenant_id)
    return [_to_response(d) for d in ListTemplatesHandler(templates).handle(tenant_id)]


@router.post("", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
def create_template(
    data: TemplateCreate,
    current_user=Depends(require_permission("template.create")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    templates, _, _ = _repos(db, tenant_id)
    result = CreateTemplateHandler(templates, _uow(db)).handle(
        CreateTemplateCommand(
            tenant_id=tenant_id, code=data.code, name=data.name,
            is_active=data.is_active,
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_response(result.unwrap())


@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(
    template_id: str,
    current_user=Depends(require_permission("template.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_template(db, template_id, tenant_id)
    templates, _, _ = _repos(db, tenant_id)
    result = GetTemplateHandler(templates).handle(tenant_id, template_id)
    if result.is_failure:
        raise _fail(result)
    return _to_response(result.unwrap())


@router.put("/{template_id}", response_model=TemplateResponse)
def update_template(
    template_id: str,
    data: TemplateUpdate,
    current_user=Depends(require_permission("template.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_template(db, template_id, tenant_id)
    templates, _, _ = _repos(db, tenant_id)
    result = UpdateTemplateHandler(templates, _uow(db)).handle(
        UpdateTemplateCommand(
            tenant_id=tenant_id, template_id=template_id,
            name=data.name, is_active=data.is_active,
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_response(result.unwrap())


# ---------------------------------------------------------------------------
# Version lifecycle
# ---------------------------------------------------------------------------

@router.post("/{template_id}/versions", response_model=VersionResponse, status_code=status.HTTP_201_CREATED)
def create_version(
    template_id: str,
    data: VersionContent,
    current_user=Depends(require_permission("template.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_template(db, template_id, tenant_id)
    templates, versions, definitions = _repos(db, tenant_id)
    result = CreateVersionHandler(templates, versions, definitions, _uow(db)).handle(
        CreateVersionCommand(
            tenant_id=tenant_id,
            template_id=template_id,
            body_html=data.body_html,
            allowed_schema=data.allowed_schema,
            bindings=data.bindings,
            output_capabilities=data.output_capabilities,
            asset_refs=data.asset_refs,
            localization_variants=data.localization_variants,
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_version_response(result.unwrap())


@router.get("/{template_id}/versions", response_model=list[VersionResponse])
def list_versions(
    template_id: str,
    current_user=Depends(require_permission("template.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_template(db, template_id, tenant_id)
    _, versions, definitions = _repos(db, tenant_id)
    return [
        _to_version_response(d)
        for d in ListVersionsHandler(versions, definitions).handle(tenant_id, template_id)
    ]


@router.get("/{template_id}/versions/{number}", response_model=VersionResponse)
def get_version(
    template_id: str,
    number: int,
    current_user=Depends(require_permission("template.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_version(db, template_id, number, tenant_id)
    _, versions, definitions = _repos(db, tenant_id)
    result = GetVersionHandler(versions, definitions).handle(tenant_id, template_id, number)
    if result.is_failure:
        raise _fail(result)
    return _to_version_response(result.unwrap())


@router.put("/{template_id}/versions/{number}", response_model=VersionResponse)
def update_version(
    template_id: str,
    number: int,
    data: VersionUpdate,
    current_user=Depends(require_permission("template.update")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_version(db, template_id, number, tenant_id)
    _, versions, definitions = _repos(db, tenant_id)
    result = UpdateVersionHandler(versions, definitions, _uow(db)).handle(
        UpdateVersionCommand(
            tenant_id=tenant_id,
            template_id=template_id,
            number=number,
            body_html=data.body_html,
            allowed_schema=data.allowed_schema,
            bindings=data.bindings,
            output_capabilities=data.output_capabilities,
            asset_refs=data.asset_refs,
            localization_variants=data.localization_variants,
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_version_response(result.unwrap())


@router.post("/{template_id}/versions/{number}/publish", response_model=VersionResponse)
def publish_version(
    template_id: str,
    number: int,
    data: PublishRequest | None = None,
    current_user=Depends(require_permission("template.publish")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_version(db, template_id, number, tenant_id)
    _, versions, definitions = _repos(db, tenant_id)
    result = PublishVersionHandler(versions, definitions, _uow(db)).handle(
        PublishVersionCommand(
            tenant_id=tenant_id,
            template_id=template_id,
            number=number,
            effective_from=data.effective_from if data else None,
        )
    )
    if result.is_failure:
        raise _fail(result)
    return _to_version_response(result.unwrap())


@router.post("/{template_id}/versions/{number}/retire", response_model=VersionResponse)
def retire_version(
    template_id: str,
    number: int,
    current_user=Depends(require_permission("template.retire")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    _probe_version(db, template_id, number, tenant_id)
    _, versions, definitions = _repos(db, tenant_id)
    result = RetireVersionHandler(versions, definitions, _uow(db)).handle(
        RetireVersionCommand(tenant_id=tenant_id, template_id=template_id, number=number)
    )
    if result.is_failure:
        raise _fail(result)
    return _to_version_response(result.unwrap())


# ---------------------------------------------------------------------------
# Rendering (preview / pdf) — sandboxed; never issues documents
# ---------------------------------------------------------------------------

def _render(db: Session, tenant_id: str, template_id: str, number: int, request: PreviewRequest):
    _probe_version(db, template_id, number, tenant_id)
    _, versions, definitions = _repos(db, tenant_id)
    result = RenderHtmlHandler(versions, definitions).handle(
        RenderCommand(
            tenant_id=tenant_id,
            template_id=template_id,
            number=number,
            payload=request.payload,
            locale=request.locale,
        )
    )
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


@router.post("/{template_id}/versions/{number}/preview", response_class=HTMLResponse)
def preview_version(
    template_id: str,
    number: int,
    request: PreviewRequest,
    current_user=Depends(require_permission("template.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    html, _locale = _render(db, tenant_id, template_id, number, request)
    return html


@router.post("/{template_id}/versions/{number}/pdf")
def render_version_pdf(
    template_id: str,
    number: int,
    request: PreviewRequest,
    current_user=Depends(require_permission("template.view")),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    html, _locale = _render(db, tenant_id, template_id, number, request)
    try:
        pdf = render_html_to_pdf(html=html)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"PDF runtime unavailable: {exc}",
        ) from exc
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="preview.pdf"'},
    )
