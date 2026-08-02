from __future__ import annotations

from app.domains.shared.exceptions import ConflictError


class DuplicateResultError(ConflictError):
    pass
