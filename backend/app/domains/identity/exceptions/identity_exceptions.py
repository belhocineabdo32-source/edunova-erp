from __future__ import annotations

from app.domains.shared.exceptions import (
    BusinessRuleViolation,
    ConflictError,
    InvariantViolation,
    NotFoundError,
)


class DuplicateEmailError(ConflictError):
    def __init__(self, email: str) -> None:
        super().__init__("Email", email)
        self.email = email


class DuplicateUsernameError(ConflictError):
    def __init__(self, username: str) -> None:
        super().__init__("Username", username)
        self.username = username


class DuplicateRoleNameError(ConflictError):
    def __init__(self, name: str) -> None:
        super().__init__("Role name", name)
        self.name = name


class DuplicatePermissionError(ConflictError):
    def __init__(self, code: str) -> None:
        super().__init__("Permission", code)
        self.code = code


class PermissionNotFoundError(NotFoundError):
    def __init__(self, code: str) -> None:
        super().__init__("Permission", code)
        self.code = code


class CredentialNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Credential")


class InvalidUserStateError(BusinessRuleViolation):
    def __init__(self, current: str, target: str) -> None:
        super().__init__("user state transition", f"{current} -> {target}")
        self.current = current
        self.target = target


class InvalidRoleAssignmentWindowError(InvariantViolation):
    def __init__(self) -> None:
        super().__init__(
            "role assignment validity window",
            "valid_until must be after valid_from",
        )


class InvalidSessionWindowError(InvariantViolation):
    def __init__(self) -> None:
        super().__init__(
            "session validity window",
            "expires_at must be after issued_at",
        )


class CredentialInactiveError(InvariantViolation):
    def __init__(self) -> None:
        super().__init__("credential active state", "credential is inactive")


class SystemRoleProtectedError(InvariantViolation):
    def __init__(self, name: str) -> None:
        super().__init__(
            "system role immutability",
            f"role '{name}' cannot be modified or deleted",
        )
        self.name = name


class SessionAlreadyRevokedError(BusinessRuleViolation):
    def __init__(self, session_id: str) -> None:
        super().__init__("session revocation", f"session {session_id} is already revoked")
        self.session_id = session_id


class RoleAssignmentAlreadyRevokedError(BusinessRuleViolation):
    def __init__(self, assignment_id: str) -> None:
        super().__init__(
            "role assignment revocation",
            f"assignment {assignment_id} is already revoked",
        )
        self.assignment_id = assignment_id
