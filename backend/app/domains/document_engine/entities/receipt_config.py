"""ADR-045 T5 — per-tenant Payment Receipt configuration.

One configuration row per tenant: the published Template version used
for receipts, the default locale, and the OPTIONAL numbering settings
(ADR-045 Q9 — numbering is an explicit school configuration; when
disabled, generation works without a number). The sequence is a
controlled atomic counter — the format ({prefix}{sequence}) is
documented as an implementation choice, not a ratified universal
format.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.shared.aggregate_root import AggregateRoot

_MUTABLE = frozenset(
    {
        "template_id",
        "template_version",
        "locale",
        "numbering_enabled",
        "numbering_prefix",
    }
)


@dataclass(kw_only=True)
class ReceiptConfig(AggregateRoot[str]):
    tenant_id: str
    template_id: str
    template_version: int
    locale: str | None = None
    numbering_enabled: bool = False
    numbering_prefix: str = "REC-"
    next_sequence: int = 1
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.template_id or len(self.template_id) > 36:
            raise ValueError("template_id must be non-empty")
        if self.template_version < 1:
            raise ValueError("template_version must be ≥1")
        if not self.numbering_prefix or len(self.numbering_prefix) > 20:
            raise ValueError("numbering_prefix must be non-empty and ≤20 chars")
        if self.next_sequence < 1:
            raise ValueError("next_sequence must be ≥1")

    @staticmethod
    def create(
        *,
        tenant_id: str,
        template_id: str,
        template_version: int,
        locale: str | None = None,
        numbering_enabled: bool = False,
        numbering_prefix: str = "REC-",
        config_id: str | None = None,
    ) -> ReceiptConfig:
        return ReceiptConfig(
            id=config_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            template_id=template_id,
            template_version=template_version,
            locale=locale,
            numbering_enabled=numbering_enabled,
            numbering_prefix=numbering_prefix,
        )

    def apply_update(self, changes: dict[str, Any]) -> None:
        unknown = set(changes) - _MUTABLE
        if unknown:
            raise ValueError(f"Unsupported receipt config fields: {sorted(unknown)}")
        for field_name, new_value in changes.items():
            if getattr(self, field_name) != new_value:
                setattr(self, field_name, new_value)
                self._increment_version()

    def issue_number(self) -> str | None:
        """Returns the next receipt number (or None when numbering is
        disabled). The caller persists the incremented sequence."""
        if not self.numbering_enabled:
            return None
        number = f"{self.numbering_prefix}{self.next_sequence:06d}"
        self.next_sequence += 1
        self._increment_version()
        return number
