"""ADR-045 T2 — data source provisioning + resolution glue.

* ``provision_builtin_sources(tenant_id, session)`` — idempotently creates
  the T0 catalog definition rows for every built-in source (per tenant).
* ``resolve_data_source(tenant_id, session, source_code, parameters)`` —
  provisions if needed, resolves the typed retrieval service from the
  T0 registry, validates the parameters against the definition, retrieves
  the tenant-scoped payload, and validates it against the result schema.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.application.document_engine.data_sources.builtin_sources import (
    BUILTIN_SOURCES,
    RETRIEVAL_SERVICES,
)
from app.application.document_engine.registry import DataSourceRegistry
from app.domains.document_engine.entities.data_source_definition import (
    DataSourceDefinition,
)
from app.domains.document_engine.exceptions import (
    InvalidBindingError,
    InvalidDataSourceDefinitionError,
)
from app.domains.document_engine.typing.binding import validate_payload
from app.infrastructure.persistence.document_engine.repositories import (
    SqlAlchemyDataSourceRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork

_registry: DataSourceRegistry | None = None


def get_registry() -> DataSourceRegistry:
    global _registry
    if _registry is None:
        _registry = DataSourceRegistry()
        for ref, service in RETRIEVAL_SERVICES.items():
            _registry.register(ref, service)
    return _registry


def provision_builtin_sources(
    tenant_id: str, session: Session,
) -> None:
    """Idempotent per-tenant catalog provisioning for built-in sources."""
    repo = SqlAlchemyDataSourceRepository(session, tenant_id=tenant_id)
    uow = SessionUnitOfWork(session)
    for code, meta in BUILTIN_SOURCES.items():
        if repo.exists_code(tenant_id, code):
            continue
        definition = DataSourceDefinition.create(
            tenant_id=tenant_id,
            source_code=code,
            result_schema=meta["result_schema"],
            parameters=meta["parameters"],
            required_capability=meta["required_capability"],
            retrieval_ref=code,
        )
        repo.add(definition)
    uow.commit()


def _validate_parameters(
    definition: DataSourceDefinition, parameters: dict[str, Any],
) -> dict[str, Any]:
    import json

    declared = json.loads(definition.parameters)
    cleaned: dict[str, Any] = {}
    for param in declared:
        name = param["name"]
        ptype = param["type"]
        required = bool(param.get("required", False))
        if name not in parameters or parameters[name] in (None, ""):
            if required:
                raise InvalidBindingError(
                    f"Parameter '{name}' is required"
                )
            continue
        value = parameters[name]
        if ptype == "str":
            if not isinstance(value, str):
                raise InvalidBindingError(
                    f"Parameter '{name}' must be a string"
                )
        elif ptype == "int":
            if not isinstance(value, int) or isinstance(value, bool):
                raise InvalidBindingError(
                    f"Parameter '{name}' must be an integer"
                )
        elif ptype == "date":
            from datetime import date, datetime

            if not isinstance(value, (date, datetime)):
                raise InvalidBindingError(
                    f"Parameter '{name}' must be a date"
                )
            if isinstance(value, datetime):
                value = value.date()
        elif ptype == "list":
            if not isinstance(value, list):
                raise InvalidBindingError(
                    f"Parameter '{name}' must be a list"
                )
        cleaned[name] = value
    for name in parameters:
        if name not in {p["name"] for p in declared}:
            raise InvalidBindingError(
                f"Parameter '{name}' is not supported by this data source"
            )
    return cleaned


def resolve_data_source(
    tenant_id: str,
    session: Session,
    source_code: str,
    parameters: dict[str, Any],
) -> dict[str, Any]:
    """Provision (if built-in), resolve, validate parameters, retrieve the
    typed payload, validate it against the result schema. Returns the
    validated payload dict (rows + optional context fields)."""
    provision_builtin_sources(tenant_id, session)
    repo = SqlAlchemyDataSourceRepository(session, tenant_id=tenant_id)
    definition = repo.get_by_code(tenant_id, source_code)
    if definition is None or not definition.is_active:
        raise InvalidDataSourceDefinitionError(
            f"Data source {source_code!r} is not available in tenant"
        )
    cleaned = _validate_parameters(definition, parameters)
    service = get_registry().resolve(definition.retrieval_ref)
    payload = service(session, tenant_id, cleaned)
    import json

    schema = json.loads(definition.result_schema)
    validate_payload(payload, schema)
    return payload
