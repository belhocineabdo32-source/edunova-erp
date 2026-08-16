"""ADR-045 T2 — Report / Operational Form application handlers.

CRUD for configurations + run pipeline:
  parameters (validated against the data source)
    → typed payload (tenant-scoped, read-only)
    → template render (T1 sandbox)
    → HTML / PDF / XLSX (structured exporter)

The engine is a consumer/orchestrator ONLY (domain truth stays in its
bounded context; Finance is never mutated — BR-FIN-035).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from app.application.document_engine.data_sources import (
    resolve_data_source,
)
from app.application.document_engine.exporting import build_xlsx
from app.application.document_engine.rendering import (
    render_template_html,
    render_html_to_pdf,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.document_engine.entities.report_definition import (
    ReportDefinition,
)
from app.domains.document_engine.exceptions import (
    InvalidBindingError,
    InvalidDataSourceDefinitionError,
)
from app.domains.shared.result import Failure, Result
from app.infrastructure.persistence.document_engine.report_definition_repository import (
    SqlAlchemyReportDefinitionRepository,
)
from app.infrastructure.persistence.document_engine.template_repositories import (
    SqlAlchemyTemplateDefinitionRepository,
    SqlAlchemyTemplateVersionRepository,
)


# --------------------------------------------------------------------------
# CRUD
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class CreateReportCommand:
    category: str
    tenant_id: str
    code: str
    name: str
    data_source_code: str
    template_id: str
    template_version: int
    default_parameters: dict[str, Any] | None = None
    excel_schema: Any | None = None
    is_active: bool = True


class CreateReportHandler:
    def __init__(
        self,
        repository: SqlAlchemyReportDefinitionRepository,
        versions: SqlAlchemyTemplateVersionRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._versions = versions
        self._uow = uow

    def handle(self, command: CreateReportCommand) -> Result[ReportDefinition, Failure]:
        if self._repository.exists_code(
            command.tenant_id, command.category, command.code,
        ):
            return Result.failure(
                Failure(
                    code="CONFLICT",
                    message=f"{command.category} code {command.code!r} already exists in tenant",
                )
            )
        # the referenced template version must exist (same tenant)
        version = self._versions.get_by_number(
            command.template_id, command.template_version,
        )
        if version is None or version.tenant_id != command.tenant_id:
            return Result.failure(
                Failure(
                    code="VALIDATION",
                    message="Referenced template version not found in tenant",
                )
            )
        try:
            definition = ReportDefinition.create(
                category=command.category,
                tenant_id=command.tenant_id,
                code=command.code,
                name=command.name,
                data_source_code=command.data_source_code,
                template_id=command.template_id,
                template_version=command.template_version,
                default_parameters=command.default_parameters,
                excel_schema=command.excel_schema,
                is_active=command.is_active,
            )
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._repository.add(definition)
        self._uow.commit()
        return Result.success(definition)


@dataclass(frozen=True)
class UpdateReportCommand:
    category: str
    tenant_id: str
    definition_id: str
    name: str | None = None
    is_active: bool | None = None
    data_source_code: str | None = None
    template_id: str | None = None
    template_version: int | None = None
    default_parameters: dict[str, Any] | None = None
    excel_schema: Any | None = None


class UpdateReportHandler:
    def __init__(
        self,
        repository: SqlAlchemyReportDefinitionRepository,
        versions: SqlAlchemyTemplateVersionRepository,
        uow: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._versions = versions
        self._uow = uow

    def handle(self, command: UpdateReportCommand) -> Result[ReportDefinition, Failure]:
        definition = self._repository.get_by_id(command.definition_id)
        if definition is None or definition.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Report definition not found in tenant"))
        if command.template_id is not None or command.template_version is not None:
            template_id = command.template_id or definition.template_id
            version_number = command.template_version or definition.template_version
            version = self._versions.get_by_number(template_id, version_number)
            if version is None or version.tenant_id != command.tenant_id:
                return Result.failure(
                    Failure(code="VALIDATION", message="Referenced template version not found in tenant")
                )
        changes: dict[str, Any] = {}
        for field, value in (
            ("name", command.name),
            ("is_active", command.is_active),
            ("data_source_code", command.data_source_code),
            ("template_id", command.template_id),
            ("template_version", command.template_version),
        ):
            if value is not None:
                changes[field] = value
        if command.default_parameters is not None:
            changes["default_parameters"] = command.default_parameters
        if command.excel_schema is not None:
            changes["excel_schema"] = command.excel_schema
        if not changes:
            return Result.success(definition)
        try:
            definition.apply_update(changes)
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._repository.update(definition)
        self._uow.commit()
        return Result.success(definition)


class ListReportsHandler:
    def __init__(self, repository: SqlAlchemyReportDefinitionRepository) -> None:
        self._repository = repository

    def handle(self, tenant_id: str, category: str) -> list[ReportDefinition]:
        return self._repository.list_by_tenant(tenant_id, category)


class GetReportHandler:
    def __init__(self, repository: SqlAlchemyReportDefinitionRepository) -> None:
        self._repository = repository

    def handle(
        self, tenant_id: str, definition_id: str,
    ) -> Result[ReportDefinition, Failure]:
        definition = self._repository.get_by_id(definition_id)
        if definition is None or definition.tenant_id != tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Report definition not found in tenant"))
        return Result.success(definition)


# --------------------------------------------------------------------------
# Run pipeline (preview / pdf / excel)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class RunReportCommand:
    category: str
    tenant_id: str
    definition_id: str
    parameters: dict[str, Any] | None = None
    locale: str | None = None


class RunReportHandler:
    """Orchestrates: parameters → typed payload → template → html/pdf/xlsx.

    ``output`` ∈ {"html", "pdf", "excel"}. Returns
    (output_format, content_bytes_or_str, effective_locale).
    """

    def __init__(
        self,
        repository: SqlAlchemyReportDefinitionRepository,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
        session,
    ) -> None:
        self._repository = repository
        self._versions = versions
        self._definitions = definitions
        self._session = session

    def handle(
        self, command: RunReportCommand, output: str,
    ) -> Result[tuple[str, Any, str], Failure]:
        definition = self._repository.get_by_id(command.definition_id)
        if definition is None or definition.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Report definition not found in tenant"))
        if not definition.is_active:
            return Result.failure(Failure(code="VALIDATION", message="Report definition is inactive"))
        merged: dict[str, Any] = {}
        try:
            defaults = json.loads(definition.default_parameters or "{}")
            merged.update(defaults)
            if command.parameters:
                merged.update(command.parameters)
            # 1. typed payload (validates parameters against the source)
            payload = resolve_data_source(
                command.tenant_id, self._session,
                definition.data_source_code, merged,
            )
            # 2. template version + definition
            version = self._versions.get_by_number(
                definition.template_id, definition.template_version,
            )
            if version is None or version.tenant_id != command.tenant_id:
                return Result.failure(
                    Failure(code="VALIDATION", message="Referenced template version not found in tenant")
                )
            tdef = (
                self._definitions.get_by_id(version.definition_id)
                if version.definition_id else None
            )
            if tdef is None:
                return Result.failure(Failure(code="VALIDATION", message="Template version has no definition"))
        except (InvalidBindingError, InvalidDataSourceDefinitionError, ValueError) as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))

        if output == "excel":
            rows = payload.get("rows", [])
            excel_schema = (
                json.loads(definition.excel_schema)
                if definition.excel_schema else None
            )
            try:
                if isinstance(excel_schema, dict) and "sheets" in excel_schema:
                    content = build_xlsx(rows=rows, sheets=excel_schema["sheets"])
                elif isinstance(excel_schema, dict) and "columns" in excel_schema:
                    content = build_xlsx(rows=rows, columns=excel_schema["columns"])
                elif excel_schema is None:
                    content = build_xlsx(rows=rows)
                else:
                    return Result.failure(
                        Failure(code="VALIDATION", message="excel_schema must contain 'columns' or 'sheets'")
                    )
            except InvalidBindingError as exc:
                return Result.failure(Failure(code="VALIDATION", message=str(exc)))
            return Result.success(("xlsx", content, ""))

        # html / pdf path
        try:
            html, effective_locale = render_template_html(
                body_html=tdef.body_html,
                allowed_schema=json.loads(tdef.allowed_schema),
                bindings=json.loads(tdef.bindings),
                localization_variants=json.loads(tdef.localization_variants),
                payload=payload,
                locale=command.locale,
            )
        except (InvalidBindingError, Exception) as exc:
            return Result.failure(Failure(code="VALIDATION", message=f"Render failed: {exc}"))
        if output == "html":
            return Result.success(("html", html, effective_locale))
        try:
            pdf = render_html_to_pdf(html=html)
        except RuntimeError as exc:
            return Result.failure(Failure(code="RENDER_UNAVAILABLE", message=str(exc)))
        return Result.success(("pdf", pdf, effective_locale))
