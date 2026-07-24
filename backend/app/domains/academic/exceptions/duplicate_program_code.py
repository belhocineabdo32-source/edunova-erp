class DuplicateProgramCodeError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(f"Program with code '{code}' already exists")
