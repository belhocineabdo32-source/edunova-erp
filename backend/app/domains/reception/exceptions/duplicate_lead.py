class DuplicateLeadError(Exception):
    def __init__(self, phone: str) -> None:
        self.phone = phone
        super().__init__(f"Lead with phone '{phone}' already exists")
