"""ADR-045 T2 — tenant-scoped report/form definition repository."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.document_engine.entities.report_definition import (
    ReportDefinition,
)
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.document_engine.report_definition_table import (
    report_definition_table,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SqlAlchemyReportDefinitionRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, definition: ReportDefinition) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(report_definition_table).values(
                id=definition.id,
                category=definition.category,
                tenant_id=definition.tenant_id,
                code=definition.code,
                name=definition.name,
                data_source_code=definition.data_source_code,
                template_id=definition.template_id,
                template_version=definition.template_version,
                default_parameters=definition.default_parameters,
                excel_schema=definition.excel_schema,
                is_active=definition.is_active,
                created_at=definition.created_at or now,
                created_by=definition.created_by,
                updated_at=definition.updated_at or now,
                updated_by=definition.updated_by,
                version=definition.version,
            )
        )

    def update(self, definition: ReportDefinition) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected = definition._base_version
        result = self._session.execute(
            update(report_definition_table)
            .where(report_definition_table.c.id == definition.id)
            .where(report_definition_table.c.tenant_id == self._tenant_id)
            .where(report_definition_table.c.version == expected)
            .values(
                name=definition.name,
                is_active=definition.is_active,
                data_source_code=definition.data_source_code,
                template_id=definition.template_id,
                template_version=definition.template_version,
                default_parameters=definition.default_parameters,
                excel_schema=definition.excel_schema,
                updated_at=_now(),
                version=definition.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="ReportDefinition",
                detail="Report definition was modified by another transaction",
            )
        definition._base_version = definition.version

    def get_by_id(self, definition_id: str) -> ReportDefinition | None:
        query = select(report_definition_table).where(
            report_definition_table.c.id == definition_id
        )
        if self._tenant_id is not None:
            query = query.where(
                report_definition_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_entity(row) if row else None

    def get_by_code(
        self, tenant_id: str, category: str, code: str,
    ) -> ReportDefinition | None:
        row = self._session.execute(
            select(report_definition_table).where(
                report_definition_table.c.tenant_id == tenant_id,
                report_definition_table.c.category == category,
                report_definition_table.c.code == code,
            )
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    def exists_code(
        self, tenant_id: str, category: str, code: str,
    ) -> bool:
        return self.get_by_code(tenant_id, category, code) is not None

    def list_by_tenant(
        self, tenant_id: str, category: str,
    ) -> list[ReportDefinition]:
        rows = self._session.execute(
            select(report_definition_table)
            .where(report_definition_table.c.tenant_id == tenant_id)
            .where(report_definition_table.c.category == category)
            .order_by(report_definition_table.c.name)
        ).mappings().all()
        return [self._row_to_entity(r) for r in rows]

    @staticmethod
    def _row_to_entity(row) -> ReportDefinition:
        definition = ReportDefinition(
            id=row["id"],
            category=row["category"],
            tenant_id=row["tenant_id"],
            code=row["code"],
            name=row["name"],
            data_source_code=row["data_source_code"],
            template_id=row["template_id"],
            template_version=row["template_version"],
            default_parameters=row["default_parameters"],
            excel_schema=row["excel_schema"],
            is_active=row["is_active"],
            created_at=row["created_at"],
            created_by=row["created_by"],
            updated_at=row["updated_at"],
            updated_by=row["updated_by"],
        )
        definition._version = row["version"]
        definition._base_version = row["version"]
        return definition
