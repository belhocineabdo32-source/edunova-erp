from __future__ import annotations

from enum import Enum


class ProgressStatus(Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    READY_FOR_COMPLETION = "ready_for_completion"
    COMPLETED = "completed"
