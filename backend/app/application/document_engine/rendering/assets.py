"""ADR-045 T1/TQ15 — controlled tenant asset resolution (minimum contract).

Assets are referenced by VALIDATED IDs only (never filesystem paths);
resolution is strictly tenant-scoped under a configured base directory.
This is the T1 integration contract for the future Asset Library —
asset persistence/upload belongs to a later phase.
"""

from __future__ import annotations

import re
from pathlib import Path

from app.domains.document_engine.exceptions import DataSourceNotFoundError

_ASSET_ID = re.compile(r"^[a-zA-Z0-9_.-]+$")


class TenantAssetResolver:
    def __init__(self, base_path: str) -> None:
        self._base = Path(base_path)

    def resolve(self, tenant_id: str, asset_ref: str) -> Path:
        if not _ASSET_ID.match(asset_ref) or asset_ref in (".", ".."):
            raise DataSourceNotFoundError(
                f"Asset reference {asset_ref!r} is invalid"
            )
        if not re.match(r"^[a-z0-9_-]+$", tenant_id):
            raise DataSourceNotFoundError("Invalid tenant id for asset access")
        candidate = self._base / tenant_id / "assets" / asset_ref
        # the path is constructed from validated segments only — no user
        # path input can escape the tenant directory
        if not candidate.is_file():
            raise DataSourceNotFoundError(
                f"Asset {asset_ref!r} not found for tenant"
            )
        return candidate
