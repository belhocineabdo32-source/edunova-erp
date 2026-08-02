class InvalidGroupConfigurationError(Exception):
    """Group configuration violates a ratified invariant (ADR-030 §4):
    ``min_capacity <= max_capacity`` (legacy GroupCapacityException parity).
    """
