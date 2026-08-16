"""ADR-045 T2 — Reports + Operational Forms API.

Two distinct business surfaces (Q1/§3): ``/reports`` (REPORT) and
``/operational-forms`` (OPERATIONAL_FORM — printable workflow input
documents; NEVER attendance/database records). Both consume typed
tenant-scoped data sources and the T1 template system. Outputs:
preview (HTML), pdf, excel (structured exporter — controlled formulas).

Permissions: report.view/create/update/generate/export and
operational_form.view/create/update/generate (TQ18 families; no other
families exist). All endpoints tenant-scoped.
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
from app.application.document_engine.report_handlers import (
    CreateReportCommand,
    CreateReportHandler,
    GetReportHandler,
    ListReportsHandler,
    RunReportCommand,
    RunReportHandler,
    UpdateReportCommand,
    UpdateReportHandler,
)
from app.db.session import get_db
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.document_engine.report_definition_repository import (
    SqlAlchemyReportDefinitionRepository,
)
from app.infrastructure.persistence.document_engine.template_repositories import (
    SqlAlchemyTemplateDefinitionRepository,
    SqlAlchemyTemplateVersionRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.schemas.report import (
    ReportDefinitionCreate,
    ReportDefinitionResponse,
    ReportDefinitionUpdate,
    ReportRunRequest,
)

CATEGORY_PERMISSIONS = {
    "report": {
        "view": "report.view",
        "create": "report.create",
        "update": "report.update",
        "generate": "report.generate",
        "export": "report.export",
    },
    "operational_form": {
        "view": "operational_form.view",
        "create": "operational_form.create",
        "update": "operational_form.update",
        "generate": "operational_form.generate",
        "export": "operational_form.generate",
    },
}

CATEGORY_PATHS = {
    "report": "/reports",
    "operational_form": "/operational-forms",
}


def _repos(db: Session, tenant_id: str):
    return (
        SqlAlchemyReportDefinitionRepository(db, tenant_id=tenant_id),
        SqlAlchemyTemplateVersionRepository(db, tenant_id=tenant_id),
        SqlAlchemyTemplateDefinitionRepository(db, tenant_id=tenant_id),
    )


def _to_response(definition) -> ReportDefinitionResponse:
    import json as _json

    return ReportDefinitionResponse(
        id=definition.id,
        category=definition.category,
        school_id=definition.tenant_id,
        code=definition.code,
        name=definition.name,
        data_source_code=definition.data_source_code,
        template_id=definition.template_id,
        template_version=definition.template_version,
        default_parameters=_json.loads(definition.default_parameters or "{}"),
        excel_schema=(
            _json.loads(definition.excel_schema)
            if definition.excel_schema else None
        ),
        is_active=definition.is_active,
        created_at=definition.created_at,
        updated_at=definition.updated_at,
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
    if code == "RENDER_UNAVAILABLE":
        return HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail)
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


def _run(handler, command):
    try:
        result = handler.handle(command)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if result.is_failure:
        raise _fail(result)
    return result.unwrap()


def _probe(db: Session, definition_id: str, tenant_id: str) -> None:
    repo, _, _ = _repos(db, tenant_id)
    if repo.get_by_id(definition_id) is not None:
        return
    probe = SqlAlchemyReportDefinitionRepository(db)
    if probe.get_by_id(definition_id) is not None:
        raise ForbiddenHTTP("You do not have access to this definition")
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Definition not found")


def _build_router(category: str) -> APIRouter:
    perms = CATEGORY_PERMISSIONS[category]
    router = APIRouter(prefix=CATEGORY_PATHS[category], tags=[category])

    @router.get("", response_model=list[ReportDefinitionResponse])
    def list_definitions(
        current_user=Depends(require_permission(perms["view"])),
        tenant_id: str = Depends(get_current_tenant),
        db: Session = Depends(get_db),
    ):
        repo, _, _ = _repos(db, tenant_id)
        return [_to_response(d) for d in ListReportsHandler(repo).handle(tenant_id, category)]

    @router.post("", response_model=ReportDefinitionResponse, status_code=status.HTTP_201_CREATED)
    def create_definition(
        data: ReportDefinitionCreate,
        current_user=Depends(require_permission(perms["create"])),
        tenant_id: str = Depends(get_current_tenant),
        db: Session = Depends(get_db),
    ):
        repo, versions, _ = _repos(db, tenant_id)
        definition = _run(
            CreateReportHandler(repo, versions, SessionUnitOfWork(db)),
            CreateReportCommand(
                category=category,
                tenant_id=tenant_id,
                code=data.code,
                name=data.name,
                data_source_code=data.data_source_code,
                template_id=data.template_id,
                template_version=data.template_version,
                default_parameters=data.default_parameters,
                excel_schema=data.excel_schema,
                is_active=data.is_active,
            ),
        )
        return _to_response(definition)

    @router.get("/{definition_id}", response_model=ReportDefinitionResponse)
    def get_definition(
        definition_id: str,
        current_user=Depends(require_permission(perms["view"])),
        tenant_id: str = Depends(get_current_tenant),
        db: Session = Depends(get_db),
    ):
        _probe(db, definition_id, tenant_id)
        repo, _, _ = _repos(db, tenant_id)
        result = GetReportHandler(repo).handle(tenant_id, definition_id)
        if result.is_failure:
            raise _fail(result)
        return _to_response(result.unwrap())

    @router.put("/{definition_id}", response_model=ReportDefinitionResponse)
    def update_definition(
        definition_id: str,
        data: ReportDefinitionUpdate,
        current_user=Depends(require_permission(perms["update"])),
        tenant_id: str = Depends(get_current_tenant),
        db: Session = Depends(get_db),
    ):
        _probe(db, definition_id, tenant_id)
        repo, versions, _ = _repos(db, tenant_id)
        definition = _run(
            UpdateReportHandler(repo, versions, SessionUnitOfWork(db)),
            UpdateReportCommand(
                category=category,
                tenant_id=tenant_id,
                definition_id=definition_id,
                name=data.name,
                is_active=data.is_active,
                data_source_code=data.data_source_code,
                template_id=data.template_id,
                template_version=data.template_version,
                default_parameters=data.default_parameters,
                excel_schema=data.excel_schema,
            ),
        )
        return _to_response(definition)

    def _run_output(
        tenant_id: str, db: Session, definition_id: str,
        request: ReportRunRequest, output: str,
    ):
        _probe(db, definition_id, tenant_id)
        repo, versions, definitions = _repos(db, tenant_id)
        try:
            result = RunReportHandler(repo, versions, definitions, db).handle(
                RunReportCommand(
                    category=category,
                    tenant_id=tenant_id,
                    definition_id=definition_id,
                    parameters=request.parameters,
                    locale=request.locale,
                ),
                output,
            )
        except ConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        if result.is_failure:
            raise _fail(result)
        return result.unwrap()

    @router.post("/{definition_id}/preview", response_class=HTMLResponse)
    def preview_definition(
        definition_id: str,
        request: ReportRunRequest,
        current_user=Depends(require_permission(perms["view"])),
        tenant_id: str = Depends(get_current_tenant),
        db: Session = Depends(get_db),
    ):
        fmt, content, _locale = _run_output(tenant_id, db, definition_id, request, "html")
        return content

    @router.post("/{definition_id}/pdf")
    def pdf_definition(
        definition_id: str,
        request: ReportRunRequest,
        current_user=Depends(require_permission(perms["generate"])),
        tenant_id: str = Depends(get_current_tenant),
        db: Session = Depends(get_db),
    ):
        fmt, content, _locale = _run_output(tenant_id, db, definition_id, request, "pdf")
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": 'inline; filename="output.pdf"'},
        )

    @router.post("/{definition_id}/excel")
    def excel_definition(
        definition_id: str,
        request: ReportRunRequest,
        current_user=Depends(require_permission(perms["export"])),
        tenant_id: str = Depends(get_current_tenant),
        db: Session = Depends(get_db),
    ):
        fmt, content, _locale = _run_output(tenant_id, db, definition_id, request, "excel")
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="output.xlsx"'},
        )

    return router


reports_router = _build_router("report")
operational_forms_router = _build_router("operational_form")
