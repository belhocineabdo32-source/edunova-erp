from app.domains.shared.exceptions import BusinessRuleViolation


class GroupFullError(BusinessRuleViolation):
    def __init__(self, group_id: str, capacity: int) -> None:
        self.group_id = group_id
        self.capacity = capacity
        super().__init__(
            rule="group_capacity",
            detail=f"Group '{group_id}' has reached capacity ({capacity})",
        )
