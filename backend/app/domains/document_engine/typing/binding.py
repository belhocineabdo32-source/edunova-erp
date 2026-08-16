"""ADR-045 T0 — Typed Binding Foundation.

Minimal, dependency-free typed-binding validator: a TemplateDefinition
(future T1) will declare an **Allowed Data Schema**; a typed payload
produced by an authorized Data Source (future T2) is validated against
that schema BEFORE any future template rendering.

Safety by construction (TQ2/ADR-045 Q15):
  * unknown fields are rejected (extra=forbid semantics);
  * type mismatches, missing required fields, and nullability violations
    are rejected with a precise field path;
  * only the declared scalar/collection types exist — no Python
    evaluation, no arbitrary expressions, no SQL, no ORM access.

T0 ships the validator only — no template engine, no renderer.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.domains.document_engine.exceptions import InvalidBindingError

_SCALAR_TYPES = frozenset(
    {"str", "int", "float", "bool", "decimal", "date", "datetime"}
)


def _scalar_ok(field_type: str, value: Any) -> bool:
    if field_type == "str":
        return isinstance(value, str)
    if field_type == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if field_type == "float":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if field_type == "bool":
        return isinstance(value, bool)
    if field_type == "decimal":
        return isinstance(value, (int, float, Decimal))
    if field_type == "date":
        return isinstance(value, (date, datetime))
    if field_type == "datetime":
        return isinstance(value, datetime)
    return False


def _validate_field(
    path: str, spec: dict[str, Any], value: Any,
) -> None:
    """Validate one field value against its spec (recursive)."""
    field_type = spec.get("type")
    if field_type not in _SCALAR_TYPES and field_type not in ("list", "dict"):
        raise InvalidBindingError(
            f"Schema field '{path}' has unsupported type {field_type!r}"
        )
    if value is None:
        if not spec.get("nullable", False):
            raise InvalidBindingError(f"Field '{path}' is not nullable")
        return
    if field_type in ("list", "dict"):
        if field_type == "list":
            if not isinstance(value, list):
                raise InvalidBindingError(
                    f"Field '{path}' must be a list"
                )
            items = spec.get("items")
            if not isinstance(items, dict):
                raise InvalidBindingError(
                    f"Schema field '{path}' list requires an 'items' spec"
                )
            for i, item in enumerate(value):
                _validate_field(f"{path}[{i}]", items, item)
        else:
            if not isinstance(value, dict):
                raise InvalidBindingError(
                    f"Field '{path}' must be an object"
                )
            fields = spec.get("fields")
            if not isinstance(fields, dict):
                raise InvalidBindingError(
                    f"Schema field '{path}' dict requires a 'fields' spec"
                )
            for fname, fspec in fields.items():
                _validate_field(f"{path}.{fname}", fspec, value.get(fname))
            for fname in value:
                if fname not in fields:
                    raise InvalidBindingError(
                        f"Unknown field '{path}.{fname}' (extra fields "
                        "are rejected)"
                    )
        return
    if not _scalar_ok(field_type, value):
        raise InvalidBindingError(
            f"Field '{path}' must be of type {field_type}"
        )
    if field_type == "str":
        max_len = spec.get("max_length")
        if max_len is not None and len(value) > int(max_len):
            raise InvalidBindingError(
                f"Field '{path}' exceeds max_length {max_len}"
            )


def parse_allowed_schema(schema: Any) -> dict[str, Any]:
    """Parse/validate an allowed-schema payload. The schema is a mapping of
    field name → field spec {type, required?, nullable?, ...}."""
    if not isinstance(schema, dict) or not schema:
        raise InvalidBindingError(
            "Allowed data schema must be a non-empty object"
        )
    for name, spec in schema.items():
        if not isinstance(name, str) or not name:
            raise InvalidBindingError("Schema field names must be non-empty strings")
        if not isinstance(spec, dict):
            raise InvalidBindingError(
                f"Schema field '{name}' spec must be an object"
            )
        ftype = spec.get("type")
        if ftype not in _SCALAR_TYPES and ftype not in ("list", "dict"):
            raise InvalidBindingError(
                f"Schema field '{name}' has unsupported type {ftype!r}"
            )
        if ftype == "list" and not isinstance(spec.get("items"), dict):
            raise InvalidBindingError(
                f"Schema field '{name}' list requires an 'items' spec"
            )
        if ftype == "dict" and not isinstance(spec.get("fields"), dict):
            raise InvalidBindingError(
                f"Schema field '{name}' dict requires a 'fields' spec"
            )
        # nested specs are validated lazily at payload validation
    return schema


def validate_payload(
    payload: Any, schema: dict[str, Any],
) -> dict[str, Any]:
    """Validate a typed payload against an allowed data schema.

    Returns the payload unchanged on success (T0 foundation — future
    renderers consume the validated payload). Raises InvalidBindingError
    on any violation with a precise field path.
    """
    if not isinstance(payload, dict):
        raise InvalidBindingError("Payload must be an object")
    for name, spec in schema.items():
        if spec.get("required", False) and name not in payload:
            raise InvalidBindingError(f"Required field '{name}' is missing")
    for name, value in payload.items():
        if name not in schema:
            raise InvalidBindingError(
                f"Unknown field '{name}' (extra fields are rejected)"
            )
        _validate_field(name, schema[name], value)
    return payload
