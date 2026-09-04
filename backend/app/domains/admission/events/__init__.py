from app.domains.admission.events.admission_contact_recorded import (
    AdmissionContactRecorded,
)
from app.domains.admission.events.admission_contact_scheduled import (
    AdmissionContactScheduled,
)
from app.domains.admission.events.admission_management_decision_recorded import (
    AdmissionManagementDecisionRecorded,
)
from app.domains.admission.events.admission_request_cancelled import (
    AdmissionRequestCancelled,
)
from app.domains.admission.events.admission_request_created import (
    AdmissionRequestCreated,
)
from app.domains.admission.events.admission_request_status_changed import (
    AdmissionRequestStatusChanged,
)
from app.domains.admission.events.enrollment_requested import EnrollmentRequested
from app.domains.admission.events.placement_level_overridden import (
    PlacementLevelOverridden,
)
from app.domains.admission.events.placement_test_completed import (
    PlacementTestCompleted,
)
from app.domains.admission.events.placement_test_scheduled import (
    PlacementTestScheduled,
)

__all__ = [
    "AdmissionContactRecorded",
    "AdmissionContactScheduled",
    "AdmissionManagementDecisionRecorded",
    "AdmissionRequestCancelled",
    "AdmissionRequestCreated",
    "AdmissionRequestStatusChanged",
    "EnrollmentRequested",
    "PlacementLevelOverridden",
    "PlacementTestCompleted",
    "PlacementTestScheduled",
]
