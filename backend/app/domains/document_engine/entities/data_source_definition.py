from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.domains.document_engine.exceptions import (
    InvalidDataSourceDefinitionError,
)
from app.domains.document_engine.identifiers import DataSourceDefinitionId
from app.domains.document_engine.typing.binding import parse_allowed_schema
from app.domains.shared.aggregate_root import AggregateRoot

# ADR-045 T0/TQ2 — Typed Data Source Catalog foundation.
#
# A definition holds METADATA ONLY: source code, allowed result schema,
# typed parameter definitions, the required authorization capability
# (informational in T0 — no permission exists yet), and a retrieval
# reference (the name of a typed retrieval service registered in the
# application-layer registry).
#
# SAFETY BY CONSTRUCTION (Q15): there are NO sql/query/expression/exec
# fields on this entity — raw SQL, arbitrary ORM queries, and arbitrary
# Python execution are structurally impossible here. Retrieval happens
# exclusively through code-registered typed services.

# dots allowed for namespaced builtin sources (e.g. finance.payment_list)
_CODE = re.compile(r"^[a-z0-9_.-]+$")
_REF = re.compile(r"^[a-z0-9_.-]+$")
_PARAM_TYPES = frozenset(
    {"str", "int", "float", "bool", "date", "datetime", "list"}
)


def _parse_parameters(raw: str) -> list[dict[str, Any]]:
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:  # pragma: no cover - trivial
        raise InvalidDataSourceDefinitionError(
            f"Parameters must be valid JSON: {exc}"
        ) from exc
    if not isinstance(parsed, list):
        raise InvalidDataSourceDefinitionError("Parameters must be a list")
    for param in parsed:
        if not isinstance(param, dict):
            raise InvalidDataSourceDefinitionError(
                "Each parameter definition must be an object"
            )
        if not _CODE.match(str(param.get("name", ""))):
            raise InvalidDataSourceDefinitionError(
                "Parameter 'name' must match [a-z0-9_]+"
            )
        if param.get("type") not in _PARAM_TYPES:
            raise InvalidDataSourceDefinitionError(
                f"Parameter '{param.get('name')}' has unsupported type "
                f"{param.get('type')!r}"
            )
    return parsed


@dataclass(kw_only=True)
class DataSourceDefinition(AggregateRoot[DataSourceDefinitionId]):
    tenant_id: str
    source_code: str
    result_schema: str  # JSON — the Allowed Data Schema (validated on create)
    parameters: str  # JSON list of typed parameter definitions
    required_capability: str
    retrieval_ref: str  # registered typed retrieval service name
    is_active: bool = True
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None

    @staticmethod
    def create(
        *,
        tenant_id: str,
        source_code: str,
        result_schema: dict[str, Any],
        parameters: list[dict[str, Any]],
        required_capability: str,
        retrieval_ref: str,
        is_active: bool = True,
        definition_id: DataSourceDefinitionId | None = None,
    ) -> DataSourceDefinition:
        if not _CODE.match(source_code):
            raise InvalidDataSourceDefinitionError(
                "source_code must match [a-z0-9_.-]+"
            )
        if not _REF.match(retrieval_ref):
            raise InvalidDataSourceDefinitionError(
                "retrieval_ref must match [a-z0-9_.-]+"
            )
        if not required_capability or len(required_capability) > 100:
            raise InvalidDataSourceDefinitionError(
                "required_capability must be non-empty and ≤100 characters"
            )
        # Schema/parameters validation (typed binding foundation).
        try:
            schema = parse_allowed_schema(result_schema)
        except Exception as exc:
            raise InvalidDataSourceDefinitionError(str(exc)) from exc
        params_raw = json.dumps(parameters, sort_keys=True)
        parsed_params = _parse_parameters(params_raw)
        return DataSourceDefinition(
            id=definition_id or DataSourceDefinitionId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            source_code=source_code,
            result_schema=json.dumps(schema, sort_keys=True),
            parameters=json.dumps(parsed_params, sort_keys=True),
            required_capability=required_capability,
            retrieval_ref=retrieval_ref,
            is_active=is_active,
        )

    def activate(self) -> None:
        self.is_active = True
        self._increment_version()

    def deactivate(self) -> None:
        self.is_active = False
        self._increment_version()
