from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class DocumentMetadataId(Identifier[str]):
    """ADR-045 T0 — strongly typed document metadata identifier."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "DocumentMetadataId")
        super().__init__(value)


class DataSourceDefinitionId(Identifier[str]):
    """ADR-045 T0 — strongly typed data source definition identifier."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "DataSourceDefinitionId")
        super().__init__(value)


class GenerationRequestId(Identifier[str]):
    """ADR-045 T0 — strongly typed generation request identifier."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "GenerationRequestId")
        super().__init__(value)
