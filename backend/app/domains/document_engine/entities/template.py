from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.shared.aggregate_root import AggregateRoot

_CODE = re.compile(r"^[a-z0-9_-]+$")

# ADR-045 T1 — generic Template domain. A Template is a tenant-owned,
# versioned container. Business meaning (Report/Form/Official Document)
# is NOT encoded here — templates are generic rendering artifacts (TQ1).

_MUTABLE_DETAILS = frozenset({"name", "is_active"})


@dataclass(kw_only=True)
class Template(AggregateRoot[str]):
    tenant_id: str
    code: str
    name: str
    is_active: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    def __post_init__(self) -> None:
        if not _CODE.match(self.code) or len(self.code) > 50:
            raise ValueError("Template code must match [a-z0-9_-]+ (max 50)")
        if not self.name or len(self.name) > 100:
            raise ValueError("Template name must be non-empty and ≤100 chars")

    @staticmethod
    def create(
        *,
        tenant_id: str,
        code: str,
        name: str,
        is_active: bool = True,
        template_id: str | None = None,
    ) -> Template:
        return Template(
            id=template_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            code=code,
            name=name,
            is_active=is_active,
        )

    def apply_update(self, changes: dict[str, Any]) -> None:
        unknown = set(changes) - _MUTABLE_DETAILS
        if unknown:
            raise ValueError(f"Unsupported template fields: {sorted(unknown)}")
        for field_name, new_value in changes.items():
            if field_name == "name" and (not new_value or len(new_value) > 100):
                raise ValueError("Template name must be non-empty and ≤100 chars")
            if getattr(self, field_name) != new_value:
                setattr(self, field_name, new_value)
                self._increment_version()
