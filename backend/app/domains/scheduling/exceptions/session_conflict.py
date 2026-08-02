from app.domains.shared.exceptions import ConflictError


class SessionConflictError(ConflictError):
    def __init__(self, message: str) -> None:
        super().__init__(entity_type="Session", detail=message)
