from __future__ import annotations

from dataclasses import dataclass


@dataclass(kw_only=True)
class AuditPolicy:
    retain_transaction_days: int = 3650
    require_refund_authorization: bool = True
    require_discount_authorization: bool = True
