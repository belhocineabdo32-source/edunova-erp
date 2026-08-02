from __future__ import annotations

from app.domains.shared import NotFoundError


class WorkflowVersionNotFoundError(NotFoundError):
    def __init__(self, message: str = "") -> None:
        super().__init__(entity_type="WorkflowVersion", entity_id=message)
