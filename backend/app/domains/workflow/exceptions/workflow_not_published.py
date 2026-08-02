from __future__ import annotations

from app.domains.shared import BusinessRuleViolation


class WorkflowNotPublishedError(BusinessRuleViolation):
    def __init__(self, message: str = "") -> None:
        super().__init__(rule="workflow_not_published", detail=message)
