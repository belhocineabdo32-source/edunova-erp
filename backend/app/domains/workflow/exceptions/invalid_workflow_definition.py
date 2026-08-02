from __future__ import annotations

from app.domains.shared import ValidationError


class InvalidWorkflowDefinitionError(ValidationError):
    def __init__(self, message: str = "") -> None:
        super().__init__(field="workflow_definition", reason=message)
