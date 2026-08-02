from __future__ import annotations

from app.domains.shared.exceptions import BusinessRuleViolation


class RetakeNotAllowedError(BusinessRuleViolation):
    pass
