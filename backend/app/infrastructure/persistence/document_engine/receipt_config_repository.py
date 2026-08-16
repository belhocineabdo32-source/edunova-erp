"""ADR-045 T5 — tenant-scoped ReceiptConfig repository."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.document_engine.entities.receipt_config import ReceiptConfig
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.document_engine.receipt_config_table import (
    receipt_config_table,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SqlAlchemyReceiptConfigRepository:
    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def add(self, config: ReceiptConfig) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        now = _now()
        self._session.execute(
            insert(receipt_config_table).values(
                id=config.id,
                tenant_id=config.tenant_id,
                template_id=config.template_id,
                template_version=config.template_version,
                locale=config.locale,
                numbering_enabled=config.numbering_enabled,
                numbering_prefix=config.numbering_prefix,
                next_sequence=config.next_sequence,
                created_at=config.created_at or now,
                updated_at=config.updated_at or now,
                version=config.version,
            )
        )

    def update(self, config: ReceiptConfig) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected = config._base_version
        result = self._session.execute(
            update(receipt_config_table)
            .where(receipt_config_table.c.id == config.id)
            .where(receipt_config_table.c.tenant_id == self._tenant_id)
            .where(receipt_config_table.c.version == expected)
            .values(
                template_id=config.template_id,
                template_version=config.template_version,
                locale=config.locale,
                numbering_enabled=config.numbering_enabled,
                numbering_prefix=config.numbering_prefix,
                next_sequence=config.next_sequence,
                updated_at=_now(),
                version=config.version,
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="ReceiptConfig",
                detail="Receipt config was modified by another transaction",
            )
        config._base_version = config.version

    def get_by_tenant(self, tenant_id: str) -> ReceiptConfig | None:
        row = self._session.execute(
            select(receipt_config_table)
            .where(receipt_config_table.c.tenant_id == tenant_id)
            .limit(1)
        ).mappings().first()
        return self._row_to_entity(row) if row else None

    def get_by_id(self, config_id: str) -> ReceiptConfig | None:
        query = select(receipt_config_table).where(
            receipt_config_table.c.id == config_id
        )
        if self._tenant_id is not None:
            query = query.where(
                receipt_config_table.c.tenant_id == self._tenant_id
            )
        row = self._session.execute(query).mappings().first()
        return self._row_to_entity(row) if row else None

    @staticmethod
    def _row_to_entity(row) -> ReceiptConfig:
        c = ReceiptConfig(
            id=row["id"],
            tenant_id=row["tenant_id"],
            template_id=row["template_id"],
            template_version=row["template_version"],
            locale=row["locale"],
            numbering_enabled=row["numbering_enabled"],
            numbering_prefix=row["numbering_prefix"],
            next_sequence=row["next_sequence"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        c._version = row["version"]
        c._base_version = row["version"]
        return c
