from __future__ import annotations

from app.domains.classes.events.class_activated import ClassActivated
from app.domains.classes.events.class_created import ClassCreated
from app.domains.classes.events.class_deactivated import ClassDeactivated
from app.domains.classes.events.class_updated import ClassUpdated

__all__ = [
    "ClassActivated",
    "ClassCreated",
    "ClassDeactivated",
    "ClassUpdated",
]