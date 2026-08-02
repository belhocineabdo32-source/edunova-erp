class InvalidGroupStateError(Exception):
    """Rejected status transition (ADR-030 §5 matrix) or terminal-state write."""
