from app.domains.shared.exceptions import ConflictError


class DuplicateProgramCodeError(ConflictError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(entity_type="Program", detail=f"code '{code}' already exists")
