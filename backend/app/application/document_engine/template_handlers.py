"""ADR-045 T1 — template management + rendering application handlers.

Lifecycle: DRAFT (editable) → PUBLISHED (immutable) → RETIRED.
Publish validates the definition (compiles + binding schema) and freezes
it. Rendering uses ONLY the sandboxed renderer — the engine never
touches the database or executes SQL/ORM/arbitrary code (§7/§16).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.application.document_engine.rendering import (
    render_template_html,
    validate_template_compiles,
)
from app.application.document_engine.template_dtos import (
    TemplateDefinitionDTO,
    TemplateDTO,
    TemplateVersionDTO,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.document_engine.entities.template import Template
from app.domains.document_engine.entities.template_version import (
    DRAFT,
    TemplateDefinition,
    TemplateVersion,
)
from app.domains.document_engine.exceptions import (
    InvalidBindingError,
    InvalidGenerationStateError,
)
from app.domains.shared.result import Failure, Result
from app.infrastructure.persistence.document_engine.template_repositories import (
    SqlAlchemyTemplateDefinitionRepository,
    SqlAlchemyTemplateRepository,
    SqlAlchemyTemplateVersionRepository,
)


def _definition_dto(d: TemplateDefinition) -> TemplateDefinitionDTO:
    return TemplateDefinitionDTO(
        id=d.id,
        version_id=d.version_id,
        body_html=d.body_html,
        allowed_schema=json.loads(d.allowed_schema),
        bindings=json.loads(d.bindings),
        output_capabilities=json.loads(d.output_capabilities),
        asset_refs=json.loads(d.asset_refs),
        localization_variants=json.loads(d.localization_variants),
    )


def _version_dto(v: TemplateVersion, d: TemplateDefinition | None) -> TemplateVersionDTO:
    return TemplateVersionDTO(
        id=v.id,
        tenant_id=v.tenant_id,
        template_id=v.template_id,
        number=v.number,
        status=v.status,
        effective_from=v.effective_from,
        definition_id=v.definition_id,
        definition=_definition_dto(d) if d else None,
    )


# --------------------------------------------------------------------------
# Template CRUD
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class CreateTemplateCommand:
    tenant_id: str
    code: str
    name: str
    is_active: bool = True


class CreateTemplateHandler:
    def __init__(self, repository: SqlAlchemyTemplateRepository, uow: UnitOfWork) -> None:
        self._repository = repository
        self._uow = uow

    def handle(self, command: CreateTemplateCommand) -> Result[TemplateDTO, Failure]:
        if self._repository.exists_code(command.tenant_id, command.code):
            return Result.failure(
                Failure(code="CONFLICT", message=f"Template code {command.code!r} already exists in tenant")
            )
        try:
            template = Template.create(
                tenant_id=command.tenant_id,
                code=command.code,
                name=command.name,
                is_active=command.is_active,
            )
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._repository.add(template)
        self._uow.commit()
        return Result.success(self._dto(template))

    @staticmethod
    def _dto(t: Template) -> TemplateDTO:
        return TemplateDTO(
            id=t.id, tenant_id=t.tenant_id, code=t.code, name=t.name,
            is_active=t.is_active, created_at=t.created_at, updated_at=t.updated_at,
        )


@dataclass(frozen=True)
class UpdateTemplateCommand:
    tenant_id: str
    template_id: str
    name: str | None = None
    is_active: bool | None = None


class UpdateTemplateHandler:
    def __init__(self, repository: SqlAlchemyTemplateRepository, uow: UnitOfWork) -> None:
        self._repository = repository
        self._uow = uow

    def handle(self, command: UpdateTemplateCommand) -> Result[TemplateDTO, Failure]:
        template = self._repository.get_by_id(command.template_id)
        if template is None or template.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Template not found in tenant"))
        changes = {
            k: v for k, v in {
                "name": command.name,
                "is_active": command.is_active,
            }.items() if v is not None
        }
        if not changes:
            return Result.success(CreateTemplateHandler._dto(template))
        try:
            template.apply_update(changes)
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._repository.update(template)
        self._uow.commit()
        return Result.success(CreateTemplateHandler._dto(template))


class ListTemplatesHandler:
    def __init__(self, repository: SqlAlchemyTemplateRepository) -> None:
        self._repository = repository

    def handle(self, tenant_id: str) -> list[TemplateDTO]:
        return [
            CreateTemplateHandler._dto(t)
            for t in self._repository.list_by_tenant(tenant_id)
        ]


class GetTemplateHandler:
    def __init__(self, repository: SqlAlchemyTemplateRepository) -> None:
        self._repository = repository

    def handle(self, tenant_id: str, template_id: str) -> Result[TemplateDTO, Failure]:
        template = self._repository.get_by_id(template_id)
        if template is None or template.tenant_id != tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Template not found in tenant"))
        return Result.success(CreateTemplateHandler._dto(template))


# --------------------------------------------------------------------------
# Version lifecycle
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class CreateVersionCommand:
    tenant_id: str
    template_id: str
    body_html: str
    allowed_schema: dict[str, Any]
    bindings: dict[str, str]
    output_capabilities: list[str]
    asset_refs: list[str]
    localization_variants: dict[str, Any]


class CreateVersionHandler:
    def __init__(
        self,
        templates: SqlAlchemyTemplateRepository,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
        uow: UnitOfWork,
    ) -> None:
        self._templates = templates
        self._versions = versions
        self._definitions = definitions
        self._uow = uow

    def handle(self, command: CreateVersionCommand) -> Result[TemplateVersionDTO, Failure]:
        template = self._templates.get_by_id(command.template_id)
        if template is None or template.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Template not found in tenant"))
        try:
            validate_template_compiles(command.body_html)
        except InvalidBindingError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        number = self._versions.next_number(command.template_id)
        version = TemplateVersion.create(
            tenant_id=command.tenant_id,
            template_id=command.template_id,
            number=number,
        )
        try:
            definition = TemplateDefinition.create(
                tenant_id=command.tenant_id,
                version_id=version.id,
                body_html=command.body_html,
                allowed_schema=command.allowed_schema,
                bindings=command.bindings,
                output_capabilities=command.output_capabilities,
                asset_refs=command.asset_refs,
                localization_variants=command.localization_variants,
            )
        except (InvalidBindingError, ValueError) as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        version.attach_definition(definition.id)
        self._versions.add(version)
        self._definitions.add(definition)
        self._uow.commit()
        return Result.success(_version_dto(version, definition))


@dataclass(frozen=True)
class UpdateVersionCommand:
    tenant_id: str
    template_id: str
    number: int
    body_html: str | None = None
    allowed_schema: dict[str, Any] | None = None
    bindings: dict[str, str] | None = None
    output_capabilities: list[str] | None = None
    asset_refs: list[str] | None = None
    localization_variants: dict[str, Any] | None = None


class UpdateVersionHandler:
    def __init__(
        self,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
        uow: UnitOfWork,
    ) -> None:
        self._versions = versions
        self._definitions = definitions
        self._uow = uow

    def handle(self, command: UpdateVersionCommand) -> Result[TemplateVersionDTO, Failure]:
        version = self._versions.get_by_number(command.template_id, command.number)
        if version is None or version.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Template version not found in tenant"))
        if version.status != DRAFT:
            return Result.failure(
                Failure(code="CONFLICT", message=f"Version {version.number} is {version.status} — published versions are immutable (create a new version for changes)")
            )
        definition = (
            self._definitions.get_by_id(version.definition_id)
            if version.definition_id else None
        )
        if definition is None:
            return Result.failure(Failure(code="NOT_FOUND", message="Template version has no definition"))
        try:
            if command.body_html is not None:
                validate_template_compiles(command.body_html)
            definition.apply_update(
                body_html=command.body_html,
                allowed_schema=command.allowed_schema,
                bindings=command.bindings,
                output_capabilities=command.output_capabilities,
                asset_refs=command.asset_refs,
                localization_variants=command.localization_variants,
            )
        except InvalidBindingError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        except ValueError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._definitions.update(definition)
        self._uow.commit()
        return Result.success(_version_dto(version, definition))


@dataclass(frozen=True)
class PublishVersionCommand:
    tenant_id: str
    template_id: str
    number: int
    effective_from: datetime | None = None


class PublishVersionHandler:
    def __init__(
        self,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
        uow: UnitOfWork,
    ) -> None:
        self._versions = versions
        self._definitions = definitions
        self._uow = uow

    def handle(self, command: PublishVersionCommand) -> Result[TemplateVersionDTO, Failure]:
        version = self._versions.get_by_number(command.template_id, command.number)
        if version is None or version.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Template version not found in tenant"))
        definition = (
            self._definitions.get_by_id(version.definition_id)
            if version.definition_id else None
        )
        if definition is None:
            return Result.failure(Failure(code="VALIDATION", message="A version must have a definition before publishing"))
        try:
            validate_template_compiles(definition.body_html)
            version.publish(command.effective_from)
        except (InvalidBindingError, InvalidGenerationStateError) as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._versions.update(version)
        self._uow.commit()
        return Result.success(_version_dto(version, definition))


@dataclass(frozen=True)
class RetireVersionCommand:
    tenant_id: str
    template_id: str
    number: int


class RetireVersionHandler:
    def __init__(
        self,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
        uow: UnitOfWork,
    ) -> None:
        self._versions = versions
        self._definitions = definitions
        self._uow = uow

    def handle(self, command: RetireVersionCommand) -> Result[TemplateVersionDTO, Failure]:
        version = self._versions.get_by_number(command.template_id, command.number)
        if version is None or version.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Template version not found in tenant"))
        try:
            version.retire()
        except InvalidGenerationStateError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        self._versions.update(version)
        self._uow.commit()
        definition = (
            self._definitions.get_by_id(version.definition_id)
            if version.definition_id else None
        )
        return Result.success(_version_dto(version, definition))


class ListVersionsHandler:
    def __init__(
        self,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
    ) -> None:
        self._versions = versions
        self._definitions = definitions

    def handle(self, tenant_id: str, template_id: str) -> list[TemplateVersionDTO]:
        result: list[TemplateVersionDTO] = []
        for v in self._versions.list_by_template(template_id):
            if v.tenant_id != tenant_id:
                continue
            d = (
                self._definitions.get_by_id(v.definition_id)
                if v.definition_id else None
            )
            result.append(_version_dto(v, d))
        return result


class GetVersionHandler:
    def __init__(
        self,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
    ) -> None:
        self._versions = versions
        self._definitions = definitions

    def handle(self, tenant_id: str, template_id: str, number: int) -> Result[TemplateVersionDTO, Failure]:
        version = self._versions.get_by_number(template_id, number)
        if version is None or version.tenant_id != tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Template version not found in tenant"))
        definition = (
            self._definitions.get_by_id(version.definition_id)
            if version.definition_id else None
        )
        return Result.success(_version_dto(version, definition))


# --------------------------------------------------------------------------
# Rendering (preview / pdf) — sandboxed, no DB/domain access
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class RenderCommand:
    tenant_id: str
    template_id: str
    number: int
    payload: dict[str, Any] | None = None
    locale: str | None = None


class RenderHtmlHandler:
    def __init__(
        self,
        versions: SqlAlchemyTemplateVersionRepository,
        definitions: SqlAlchemyTemplateDefinitionRepository,
    ) -> None:
        self._versions = versions
        self._definitions = definitions

    def handle(self, command: RenderCommand) -> Result[tuple[str, str], Failure]:
        """Returns (rendered_html, effective_locale). Preview semantics:
        rendering only — never issues/persists a business document."""
        version = self._versions.get_by_number(command.template_id, command.number)
        if version is None or version.tenant_id != command.tenant_id:
            return Result.failure(Failure(code="NOT_FOUND", message="Template version not found in tenant"))
        # Preview is allowed for any non-deleted version state (rendering
        # only — preview is not issuance).
        definition = (
            self._definitions.get_by_id(version.definition_id)
            if version.definition_id else None
        )
        if definition is None:
            return Result.failure(Failure(code="NOT_FOUND", message="Template version has no definition"))
        try:
            html, effective_locale = render_template_html(
                body_html=definition.body_html,
                allowed_schema=json.loads(definition.allowed_schema),
                bindings=json.loads(definition.bindings),
                localization_variants=json.loads(definition.localization_variants),
                payload=command.payload,
                locale=command.locale,
            )
        except InvalidBindingError as exc:
            return Result.failure(Failure(code="VALIDATION", message=str(exc)))
        except Exception as exc:  # sandbox security errors
            return Result.failure(Failure(code="VALIDATION", message=f"Render failed: {exc}"))
        return Result.success((html, effective_locale))
