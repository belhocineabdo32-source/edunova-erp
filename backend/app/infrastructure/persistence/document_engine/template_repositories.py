"""ADR-045 T1 — tenant-scoped template repositories (DRAFT-editable,
PUBLISHED-immutable enforced at the application layer; version-guarded
updates per the repository ConcurrencyToken convention)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.document_engine.entities.template import Template
from app.domains.document_engine.entities.template_version import (
    TemplateDefinition,
    TemplateVersion,
)
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.document_engine.template_tables import (
    template_definition_table,
    template_table,
    template_version_table,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SqlAlchemyTemplateRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, template: Template) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(template_table).values(
                id=template.id,
                tenant_id=template.tenant_id,
                code=template.code,
                name=template.name,
                is_active=template.is_active,
                created_at=template.created_at or now,
                created_by=template.created_by,
                updated_at=template.updated_at or now,
                updated_by=template.updated_by,
                version=template.version,
            )
        )

    def update(self, template: Template) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected = template._base_version
        result = self._session.execute(
            update(template_table)
            .where(template_table.c.id == template.id)
            .where(template_table.c.tenant_id == self._tenant_id)
            .where(template_table.c.version == expected)
            .values(
                name=template.name,
                is_active=template.is_active,
                updated_at=_now(),
                version=template.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Template",
                detail="Template was modified by another transaction",
            )
        template._base_version = template.version

    def get_by_id(self, template_id: str) -> Template | None:
        query = select(template_table).where(
            template_table.c.id == template_id
        )
        if self._tenant_id is not None:
            query = query.where(
                template_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_template(row) if row else None

    def get_by_code(self, tenant_id: str, code: str) -> Template | None:
        row = self._session.execute(
            select(template_table).where(
                template_table.c.tenant_id == tenant_id,
                template_table.c.code == code,
            )
        ).mappings().first()
        return self._row_to_template(row) if row else None

    def exists_code(self, tenant_id: str, code: str) -> bool:
        return self.get_by_code(tenant_id, code) is not None

    def list_by_tenant(self, tenant_id: str) -> list[Template]:
        rows = self._session.execute(
            select(template_table)
            .where(template_table.c.tenant_id == tenant_id)
            .order_by(template_table.c.name)
        ).mappings().all()
        return [self._row_to_template(r) for r in rows]

    @staticmethod
    def _row_to_template(row) -> Template:
        t = Template(
            id=row["id"],
            tenant_id=row["tenant_id"],
            code=row["code"],
            name=row["name"],
            is_active=row["is_active"],
            created_at=row["created_at"],
            created_by=row["created_by"],
            updated_at=row["updated_at"],
            updated_by=row["updated_by"],
        )
        t._version = row["version"]
        t._base_version = row["version"]
        return t


class SqlAlchemyTemplateVersionRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, version: TemplateVersion) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(template_version_table).values(
                id=version.id,
                tenant_id=version.tenant_id,
                template_id=version.template_id,
                number=version.number,
                status=version.status,
                effective_from=version.effective_from,
                definition_id=version.definition_id,
                created_at=version.created_at or now,
                created_by=version.created_by,
                updated_at=version.updated_at or now,
                updated_by=version.updated_by,
                version=version.version,
            )
        )

    def update(self, version: TemplateVersion) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected = version._base_version
        result = self._session.execute(
            update(template_version_table)
            .where(template_version_table.c.id == version.id)
            .where(template_version_table.c.tenant_id == self._tenant_id)
            .where(template_version_table.c.version == expected)
            .values(
                status=version.status,
                effective_from=version.effective_from,
                definition_id=version.definition_id,
                updated_at=_now(),
                version=version.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="TemplateVersion",
                detail="Template version was modified by another transaction",
            )
        version._base_version = version.version

    def get_by_id(self, version_id: str) -> TemplateVersion | None:
        query = select(template_version_table).where(
            template_version_table.c.id == version_id
        )
        if self._tenant_id is not None:
            query = query.where(
                template_version_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_version(row) if row else None

    def get_by_number(
        self, template_id: str, number: int,
    ) -> TemplateVersion | None:
        query = select(template_version_table).where(
            template_version_table.c.template_id == template_id,
            template_version_table.c.number == number,
        )
        if self._tenant_id is not None:
            query = query.where(
                template_version_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_version(row) if row else None

    def next_number(self, template_id: str) -> int:
        row = self._session.execute(
            select(template_version_table.c.number)
            .where(template_version_table.c.template_id == template_id)
            .order_by(template_version_table.c.number.desc())
            .limit(1)
        ).first()
        return (row[0] + 1) if row else 1

    def list_by_template(self, template_id: str) -> list[TemplateVersion]:
        query = select(template_version_table).where(
            template_version_table.c.template_id == template_id
        )
        if self._tenant_id is not None:
            query = query.where(
                template_version_table.c.tenant_id == self._tenant_id
            )
        rows = self._session.execute(
            query.order_by(template_version_table.c.number)
        ).mappings().all()
        return [self._row_to_version(r) for r in rows]

    @staticmethod
    def _row_to_version(row) -> TemplateVersion:
        v = TemplateVersion(
            id=row["id"],
            tenant_id=row["tenant_id"],
            template_id=row["template_id"],
            number=row["number"],
            status=row["status"],
            effective_from=row["effective_from"],
            definition_id=row["definition_id"],
            created_at=row["created_at"],
            created_by=row["created_by"],
            updated_at=row["updated_at"],
            updated_by=row["updated_by"],
        )
        v._version = row["version"]
        v._base_version = row["version"]
        return v


class SqlAlchemyTemplateDefinitionRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, definition: TemplateDefinition) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(template_definition_table).values(
                id=definition.id,
                tenant_id=definition.tenant_id,
                version_id=definition.version_id,
                body_html=definition.body_html,
                allowed_schema=definition.allowed_schema,
                bindings=definition.bindings,
                output_capabilities=definition.output_capabilities,
                asset_refs=definition.asset_refs,
                localization_variants=definition.localization_variants,
                created_at=definition.created_at or now,
                updated_at=definition.updated_at or now,
                version=definition.version,
            )
        )

    def update(self, definition: TemplateDefinition) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected = definition._base_version
        result = self._session.execute(
            update(template_definition_table)
            .where(template_definition_table.c.id == definition.id)
            .where(template_definition_table.c.tenant_id == self._tenant_id)
            .where(template_definition_table.c.version == expected)
            .values(
                body_html=definition.body_html,
                allowed_schema=definition.allowed_schema,
                bindings=definition.bindings,
                output_capabilities=definition.output_capabilities,
                asset_refs=definition.asset_refs,
                localization_variants=definition.localization_variants,
                updated_at=_now(),
                version=definition.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="TemplateDefinition",
                detail="Template definition was modified by another transaction",
            )
        definition._base_version = definition.version

    def get_by_id(self, definition_id: str) -> TemplateDefinition | None:
        query = select(template_definition_table).where(
            template_definition_table.c.id == definition_id
        )
        if self._tenant_id is not None:
            query = query.where(
                template_definition_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_definition(row) if row else None

    @staticmethod
    def _row_to_definition(row) -> TemplateDefinition:
        d = TemplateDefinition(
            id=row["id"],
            tenant_id=row["tenant_id"],
            version_id=row["version_id"],
            body_html=row["body_html"],
            allowed_schema=row["allowed_schema"],
            bindings=row["bindings"],
            output_capabilities=row["output_capabilities"],
            asset_refs=row["asset_refs"],
            localization_variants=row["localization_variants"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        d._version = row["version"]
        d._base_version = row["version"]
        return d
