from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class SessionId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "SessionId")
        super().__init__(value)


class CredentialId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "CredentialId")
        super().__init__(value)


class RoleAssignmentId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "RoleAssignmentId")
        super().__init__(value)


class RefreshTokenId(Identifier[str]):
    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "RefreshTokenId")
        super().__init__(value)
