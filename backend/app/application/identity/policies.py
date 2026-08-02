from __future__ import annotations

from datetime import datetime, timedelta

from app.domains.shared.guard import Guard


class SessionLifetimePolicy:
    """Config-driven session lifetime policy (blueprint Section 9.3).

    Determines the default expiry of a Session aggregate when a command
    does not supply an explicit ``expires_at``. Maps to the blueprint's
    SessionLifetimePolicy (BR-AUTH-12): refresh sessions expire after a
    configured number of days.
    """

    def __init__(self, session_ttl_days: int = 7) -> None:
        Guard.against(session_ttl_days < 1, "session_ttl_days", "must be >= 1")
        self.session_ttl_days = session_ttl_days

    def expiry_for(self, issued_at: datetime) -> datetime:
        return issued_at + timedelta(days=self.session_ttl_days)
