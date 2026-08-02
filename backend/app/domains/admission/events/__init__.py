from app.domains.admission.events.admission_pipeline_entered import (
    AdmissionPipelineEntered,
)
from app.domains.admission.events.enrollment_requested import EnrollmentRequested
from app.domains.admission.events.inquiry_received import InquiryReceived
from app.domains.admission.events.parent_contact_scheduled import (
    ParentContactScheduled,
)
from app.domains.admission.events.parent_contacted import ParentContacted
from app.domains.admission.events.preliminary_registration_created import (
    PreliminaryRegistrationCreated,
)
from app.domains.admission.events.recommendation_generated import (
    RecommendationGenerated,
)
from app.domains.admission.events.registration_cancelled import RegistrationCancelled
from app.domains.admission.events.registration_confirmed import RegistrationConfirmed
from app.domains.admission.events.registration_deferred import RegistrationDeferred

__all__ = [
    "AdmissionPipelineEntered",
    "EnrollmentRequested",
    "InquiryReceived",
    "ParentContactScheduled",
    "ParentContacted",
    "PreliminaryRegistrationCreated",
    "RecommendationGenerated",
    "RegistrationCancelled",
    "RegistrationConfirmed",
    "RegistrationDeferred",
]
