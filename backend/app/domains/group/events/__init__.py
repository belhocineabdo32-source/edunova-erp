from app.domains.group.events.capacity_adjusted import CapacityAdjusted
from app.domains.group.events.group_activated import GroupActivated
from app.domains.group.events.group_closed import GroupClosed
from app.domains.group.events.group_created import GroupCreated
from app.domains.group.events.group_name_edited import GroupNameEdited
from app.domains.group.events.merge_recommended import MergeRecommended
from app.domains.group.events.schedule_assigned import ScheduleAssigned
from app.domains.group.events.teacher_assigned import TeacherAssigned
from app.domains.group.events.tuition_adjusted import TuitionAdjusted

__all__ = [
    "CapacityAdjusted",
    "GroupActivated",
    "GroupClosed",
    "GroupCreated",
    "GroupNameEdited",
    "MergeRecommended",
    "ScheduleAssigned",
    "TeacherAssigned",
    "TuitionAdjusted",
]
