from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidBookConfigurationError(DomainError):
    """ADR-044 Phase 2 — invalid Books configuration (unsupported fields,
    backdating, retirement of retired versions, invalid composition)."""
