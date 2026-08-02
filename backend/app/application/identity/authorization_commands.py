from __future__ import annotations

from app.application.command import Command


class SwitchTenantCommand(Command):
    """Rotate the active tenant of a user (ADR-027 §7 Option C).

    Validates the user holds an active role assignment in the target tenant,
    then issues a fresh access token carrying the new ``tenant_id`` claim. No
    new session is created (ADR-027 §8). ``sid`` carries the current session id
    forward so the switched token still supports logout.
    """

    def __init__(self, user_id: str, tenant_id: str, sid: str | None = None) -> None:
        super().__init__()
        self.user_id = user_id
        self.tenant_id = tenant_id
        self.sid = sid
