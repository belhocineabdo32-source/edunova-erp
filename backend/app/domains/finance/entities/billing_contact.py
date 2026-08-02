from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class BillingContact(Entity[str]):
    name: str
    email: str
    phone: str = ""
    address: str = ""
