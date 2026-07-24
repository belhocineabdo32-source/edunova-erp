class GroupFullError(Exception):
    def __init__(self, group_id: str, capacity: int) -> None:
        self.group_id = group_id
        self.capacity = capacity
        super().__init__(f"Group '{group_id}' has reached capacity ({capacity})")
