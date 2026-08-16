from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.shared.aggregate_root import AggregateRoot

_CODE = re.compile(r"^[a-z0-9_-]+$")

# ADR-045 T2 — generic Report / Operational Form configuration.
# A configuration references the T1 Template system + a T0 Typed Data
# Source. REPORT and OPERATIONAL_FORM are DISTINCT categories (Q1/§3);
# the Operational Form is a printable workflow input/output document —
# never a database record (attendance sheet ≠ attendance authority).
# No immutable official-document lifecycle here (that is T3).

_MUTABLE = frozenset(
    {
        "name",
        "is_active",
        "data_source_code",
        "template_id",
        "template_version",
        "default_parameters",
        "excel_schema",
    }
)


@dataclass(kw_only=True)
class ReportDefinition(AggregateRoot[str]):
    category: str  # "report" | "operational_form"
    tenant_id: str
    code: str
    name: str
    data_source_code: str
    template_id: str
    template_version: int
    default_parameters: str = "{}"  # JSON
    excel_schema: str | None = None  # JSON (structured Excel schema)
    is_active: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    def __post_init__(self) -> None:
        if self.category not in ("report", "operational_form"):
            raise ValueError("category must be report or operational_form")
        if not _CODE.match(self.code) or len(self.code) > 50:
            raise ValueError("code must match [a-z0-9_-]+ (max 50)")
        if not self.name or len(self.name) > 100:
            raise ValueError("name must be non-empty and ≤100 chars")
        if not self.data_source_code or len(self.data_source_code) > 100:
            raise ValueError("data_source_code must be non-empty")
        if not self.template_id or len(self.template_id) > 36:
            raise ValueError("template_id must be non-empty")
        if self.template_version < 1:
            raise ValueError("template_version must be ≥1")

    @staticmethod
    def create(
        *,
        category: str,
        tenant_id: str,
        code: str,
        name: str,
        data_source_code: str,
        template_id: str,
        template_version: int,
        default_parameters: dict[str, Any] | None = None,
        excel_schema: Any | None = None,
        is_active: bool = True,
        definition_id: str | None = None,
    ) -> ReportDefinition:
        import json

        return ReportDefinition(
            id=definition_id or str(uuid.uuid4()),
            category=category,
            tenant_id=tenant_id,
            code=code,
            name=name,
            data_source_code=data_source_code,
            template_id=template_id,
            template_version=template_version,
            default_parameters=json.dumps(default_parameters or {}, sort_keys=True),
            excel_schema=(
                json.dumps(excel_schema, sort_keys=True)
                if excel_schema is not None else None
            ),
            is_active=is_active,
        )

    def apply_update(self, changes: dict[str, Any]) -> None:
        import json

        unknown = set(changes) - _MUTABLE
        if unknown:
            raise ValueError(f"Unsupported fields: {sorted(unknown)}")
        for field_name, new_value in changes.items():
            if field_name == "default_parameters" and new_value is not None:
                new_value = json.dumps(new_value, sort_keys=True)
            if field_name == "excel_schema" and new_value is not None:
                new_value = json.dumps(new_value, sort_keys=True)
            if getattr(self, field_name) != new_value:
                setattr(self, field_name, new_value)
                self._increment_version()
