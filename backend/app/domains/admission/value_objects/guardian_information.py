from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class GuardianInformation(ValueObject):
    full_name: str
    relationship: str
    phone: str
    email: str

    def __post_init__(self) -> None:
        if not self.full_name.strip():
            raise ValueError("Guardian full_name must not be empty")
        if not self.relationship.strip():
            raise ValueError("Guardian relationship must not be empty")
        if not self.phone.strip():
            raise ValueError("Guardian phone must not be empty")
        if not self.email.strip():
            raise ValueError("Guardian email must not be empty")
