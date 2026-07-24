from __future__ import annotations

from enum import Enum


class StepType(Enum):
    FORM = "form"
    APPROVAL = "approval"
    SERVICE_CALL = "service_call"
    CONDITIONAL = "conditional"
    NOTIFICATION = "notification"
    SUBPROCESS = "subprocess"
