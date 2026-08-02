from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from datetime import datetime
from typing import Self

from app.domains.shared.identifier import UserId


@dataclass(frozen=True)
class AuditInfo:
    created_at: datetime
    updated_at: datetime | None = None
    created_by: UserId | None = None
    updated_by: UserId | None = None
    deleted_at: datetime | None = None
    deleted_by: UserId | None = None

    def touch(
        self,
        updated_at: datetime,
        by: UserId | None = None,
    ) -> Self:
        return dataclasses.replace(
            self,
            updated_at=updated_at,
            updated_by=by,
        )

    def mark_deleted(
        self,
        deleted_at: datetime,
        by: UserId | None = None,
    ) -> Self:
        return dataclasses.replace(
            self,
            updated_at=deleted_at,
            updated_by=by,
            deleted_at=deleted_at,
            deleted_by=by,
        )
