from __future__ import annotations

from enum import Enum


class OutcomeStatus(Enum):
    ACHIEVED = "achieved"
    IN_PROGRESS = "in_progress"
    NOT_ACHIEVED = "not_achieved"
