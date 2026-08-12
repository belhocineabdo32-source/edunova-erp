from __future__ import annotations

from datetime import datetime

from app.application.command import Command


class CreateUserCommand(Command):
    """Register a new identity User aggregate.

    ``password_hash`` is an opaque, already-hashed credential (e.g. an
    Argon2id string produced by the infrastructure/API boundary). The
    Application layer never hashes or verifies plaintext passwords.
    """

    def __init__(
        self,
        email: str,
        username: str | None = None,
        person_id: str | None = None,
        password_hash: str | None = None,
        user_id: str | None = None,
    ) -> None:
        super().__init__()
        self.email = email
        self.username = username
        self.person_id = person_id
        self.password_hash = password_hash
        self.user_id = user_id


class ActivateUserCommand(Command):
    def __init__(self, user_id: str) -> None:
        super().__init__()
        self.user_id = user_id


class DeactivateUserCommand(Command):
    def __init__(self, user_id: str, reason: str | None = None) -> None:
        super().__init__()
        self.user_id = user_id
        self.reason = reason


class ReactivateUserCommand(Command):
    """BCMP-015 (ADR-041 RT-5) — symmetric suspension reversal.

    Invokes the EXISTING domain machinery ``User.reactivate()``
    (SUSPENDED -> ACTIVE + all credentials re-activated + UserReactivated
    event) — zero new domain logic; this is the application-layer wiring
    of the ratified same-record reactivation path. Not API-exposed (the
    Teacher lifecycle coordinates it; DeactivateUserCommand parity).
    """

    def __init__(self, user_id: str) -> None:
        super().__init__()
        self.user_id = user_id


class ChangePasswordCommand(Command):
    def __init__(self, user_id: str, new_password_hash: str) -> None:
        super().__init__()
        self.user_id = user_id
        self.new_password_hash = new_password_hash


class AssignRoleCommand(Command):
    def __init__(
        self,
        user_id: str,
        role_id: str,
        tenant_id: str | None = None,
        valid_from: datetime | None = None,
        valid_until: datetime | None = None,
        assignment_id: str | None = None,
    ) -> None:
        super().__init__()
        self.user_id = user_id
        self.role_id = role_id
        self.tenant_id = tenant_id
        self.valid_from = valid_from
        self.valid_until = valid_until
        self.assignment_id = assignment_id


class RevokeRoleCommand(Command):
    def __init__(self, assignment_id: str) -> None:
        super().__init__()
        self.assignment_id = assignment_id


class CreateRoleCommand(Command):
    def __init__(
        self,
        name: str,
        tenant_id: str | None = None,
        description: str | None = None,
        is_system: bool = False,
        role_id: str | None = None,
    ) -> None:
        super().__init__()
        self.name = name
        self.tenant_id = tenant_id
        self.description = description
        self.is_system = is_system
        self.role_id = role_id


class DeleteRoleCommand(Command):
    def __init__(self, role_id: str) -> None:
        super().__init__()
        self.role_id = role_id


class CreateSessionCommand(Command):
    """Persist a new Session aggregate for a refresh-token session.

    ``refresh_token_id`` is the opaque identifier of the stored token and
    ``refresh_token_hash`` its hashed value — both produced by the
    infrastructure boundary (JWT/refresh-token generation is out of scope
    for the Application layer).
    """

    def __init__(
        self,
        user_id: str,
        refresh_token_id: str,
        refresh_token_hash: str,
        issued_at: datetime | None = None,
        expires_at: datetime | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        auth_method: str = "password",
        session_id: str | None = None,
    ) -> None:
        super().__init__()
        self.user_id = user_id
        self.refresh_token_id = refresh_token_id
        self.refresh_token_hash = refresh_token_hash
        self.issued_at = issued_at
        self.expires_at = expires_at
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.auth_method = auth_method
        self.session_id = session_id


class RevokeSessionCommand(Command):
    def __init__(self, session_id: str) -> None:
        super().__init__()
        self.session_id = session_id


class ExpireSessionCommand(Command):
    def __init__(self, session_id: str) -> None:
        super().__init__()
        self.session_id = session_id
