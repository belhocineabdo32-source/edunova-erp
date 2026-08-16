"""ADR-045 T1 — TemplateVersion + TemplateDefinition entities.

Lifecycle (generic — NOT certificate/receipt/document states):
    DRAFT → PUBLISHED → RETIRED

A PUBLISHED version is IMMUTABLE — no in-place edit (ADR-044 Q10–Q12:
used versions must remain reproducible). Substantive changes create a
NEW version. A DRAFT version may be edited freely. RETIRED removes the
version from active resolution without destroying it.

The TemplateDefinition is the schema-driven content payload (TQ1):
body + allowed data schema + typed field bindings + output capabilities
+ asset references + localization variants. It is validated on every
DRAFT save and frozen at publish.

Historical preservation boundary (T1): the definition row is never
mutated after publish; a future T3 snapshot may reference version +
definition + asset/localization versions — storing only a mutable
template id would be insufficient (the T1 model prevents that).
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.document_engine.exceptions import (
    InvalidBindingError,
    InvalidGenerationStateError,
)
from app.domains.document_engine.typing.binding import parse_allowed_schema
from app.domains.shared.aggregate_root import AggregateRoot

DRAFT = "DRAFT"
PUBLISHED = "PUBLISHED"
RETIRED = "RETIRED"
_STATUSES = frozenset({DRAFT, PUBLISHED, RETIRED})

_OUTPUT_CAPABILITIES = frozenset({"html", "pdf", "print"})
_LOCALE_KEY_CHARS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789-_")


def _validate_definition_content(
    *,
    body_html: str,
    allowed_schema: Any,
    bindings: Any,
    output_capabilities: Any,
    asset_refs: Any,
    localization_variants: Any,
) -> None:
    if not isinstance(body_html, str) or not body_html.strip():
        raise InvalidBindingError("Template body_html must be non-empty")
    schema = parse_allowed_schema(allowed_schema)
    if not isinstance(bindings, dict):
        raise InvalidBindingError("bindings must be an object")
    # every binding path must resolve within the declared schema
    for name, path in bindings.items():
        if not isinstance(name, str) or not name:
            raise InvalidBindingError("Binding names must be non-empty strings")
        if not isinstance(path, str) or not path:
            raise InvalidBindingError(f"Binding '{name}' path must be non-empty")
        node: Any = schema
        for segment in path.split("."):
            if segment == "" or not isinstance(node, dict) or segment not in node:
                raise InvalidBindingError(
                    f"Binding '{name}' path '{path}' is outside the declared "
                    "allowed schema"
                )
            node = node[segment]
    if not isinstance(output_capabilities, list) or not output_capabilities:
        raise InvalidBindingError("output_capabilities must be a non-empty list")
    unknown_caps = set(output_capabilities) - _OUTPUT_CAPABILITIES
    if unknown_caps:
        raise InvalidBindingError(
            f"Unsupported output capabilities: {sorted(unknown_caps)}"
        )
    if not isinstance(asset_refs, list):
        raise InvalidBindingError("asset_refs must be a list")
    for ref in asset_refs:
        if not isinstance(ref, str) or not ref or len(ref) > 100:
            raise InvalidBindingError("Asset references must be non-empty strings")
        if any(ch not in _LOCALE_KEY_CHARS and ch not in ".-" for ch in ref):
            raise InvalidBindingError(
                f"Asset reference {ref!r} contains unsafe characters"
            )
    if not isinstance(localization_variants, dict):
        raise InvalidBindingError("localization_variants must be an object")
    for locale, variant in localization_variants.items():
        if not isinstance(locale, str) or not locale:
            raise InvalidBindingError("Locale keys must be non-empty strings")
        if any(ch not in _LOCALE_KEY_CHARS for ch in locale):
            raise InvalidBindingError(f"Locale key {locale!r} is invalid")
        if not isinstance(variant, dict):
            raise InvalidBindingError(f"Variant '{locale}' must be an object")
        direction = variant.get("direction", "ltr")
        if direction not in ("ltr", "rtl"):
            raise InvalidBindingError(
                f"Variant '{locale}' direction must be ltr or rtl"
            )
        labels = variant.get("labels")
        if labels is not None and not isinstance(labels, dict):
            raise InvalidBindingError(f"Variant '{locale}' labels must be an object")



@dataclass(kw_only=True)
class TemplateDefinition(AggregateRoot[str]):
    """Schema-driven template content (TQ1). Frozen at publish."""

    tenant_id: str
    version_id: str
    body_html: str
    allowed_schema: str  # JSON
    bindings: str  # JSON
    output_capabilities: str  # JSON
    asset_refs: str  # JSON
    localization_variants: str  # JSON
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        version_id: str,
        body_html: str,
        allowed_schema: dict[str, Any],
        bindings: dict[str, str],
        output_capabilities: list[str],
        asset_refs: list[str],
        localization_variants: dict[str, Any],
        definition_id: str | None = None,
    ) -> TemplateDefinition:
        _validate_definition_content(
            body_html=body_html,
            allowed_schema=allowed_schema,
            bindings=bindings,
            output_capabilities=output_capabilities,
            asset_refs=asset_refs,
            localization_variants=localization_variants,
        )
        return TemplateDefinition(
            id=definition_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            version_id=version_id,
            body_html=body_html,
            allowed_schema=json.dumps(allowed_schema, sort_keys=True),
            bindings=json.dumps(bindings, sort_keys=True),
            output_capabilities=json.dumps(output_capabilities, sort_keys=True),
            asset_refs=json.dumps(asset_refs, sort_keys=True),
            localization_variants=json.dumps(localization_variants, sort_keys=True),
        )

    def apply_update(
        self,
        *,
        body_html: str | None = None,
        allowed_schema: dict[str, Any] | None = None,
        bindings: dict[str, str] | None = None,
        output_capabilities: list[str] | None = None,
        asset_refs: list[str] | None = None,
        localization_variants: dict[str, Any] | None = None,
    ) -> None:
        # Re-validate the merged content as a whole.
        merged = {
            "body_html": body_html if body_html is not None else self.body_html,
            "allowed_schema": (
                json.loads(self.allowed_schema)
                if allowed_schema is None
                else allowed_schema
            ),
            "bindings": (
                json.loads(self.bindings) if bindings is None else bindings
            ),
            "output_capabilities": (
                json.loads(self.output_capabilities)
                if output_capabilities is None
                else output_capabilities
            ),
            "asset_refs": (
                json.loads(self.asset_refs) if asset_refs is None else asset_refs
            ),
            "localization_variants": (
                json.loads(self.localization_variants)
                if localization_variants is None
                else localization_variants
            ),
        }
        _validate_definition_content(**merged)
        self.body_html = merged["body_html"]
        self.allowed_schema = json.dumps(merged["allowed_schema"], sort_keys=True)
        self.bindings = json.dumps(merged["bindings"], sort_keys=True)
        self.output_capabilities = json.dumps(
            merged["output_capabilities"], sort_keys=True
        )
        self.asset_refs = json.dumps(merged["asset_refs"], sort_keys=True)
        self.localization_variants = json.dumps(
            merged["localization_variants"], sort_keys=True
        )
        self._increment_version()


@dataclass(kw_only=True)
class TemplateVersion(AggregateRoot[str]):
    tenant_id: str
    template_id: str
    number: int
    status: str = DRAFT
    effective_from: datetime | None = None
    definition_id: str | None = None
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    def __post_init__(self) -> None:
        if self.status not in _STATUSES:
            raise ValueError(f"status must be one of {sorted(_STATUSES)}")
        if self.number < 1:
            raise ValueError("Version number must be ≥1")

    @staticmethod
    def create(
        *,
        tenant_id: str,
        template_id: str,
        number: int,
        version_id: str | None = None,
    ) -> TemplateVersion:
        return TemplateVersion(
            id=version_id or str(uuid.uuid4()),
            tenant_id=tenant_id,
            template_id=template_id,
            number=number,
            status=DRAFT,
        )

    def attach_definition(self, definition_id: str) -> None:
        if self.status != DRAFT:
            raise InvalidGenerationStateError(
                f"Cannot edit a version in state {self.status}"
            )
        self.definition_id = definition_id
        self._increment_version()

    def publish(self, effective_from: datetime | None = None) -> None:
        """DRAFT → PUBLISHED. Once published the version becomes immutable:
        no definition edits, no republish."""
        if self.status != DRAFT:
            raise InvalidGenerationStateError(
                f"Cannot publish a version in state {self.status}"
            )
        if self.definition_id is None:
            raise InvalidGenerationStateError(
                "A version must have a definition before publishing"
            )
        self.status = PUBLISHED
        self.effective_from = effective_from
        self._increment_version()

    def retire(self) -> None:
        """PUBLISHED → RETIRED (removed from active resolution; preserved)."""
        if self.status != PUBLISHED:
            raise InvalidGenerationStateError(
                f"Cannot retire a version in state {self.status}"
            )
        self.status = RETIRED
        self._increment_version()
