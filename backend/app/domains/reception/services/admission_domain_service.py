from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.reception.entities.admission import Admission
from app.domains.reception.entities.lead import Lead
from app.domains.reception.events.lead_created import LeadCreated
from app.domains.reception.events.placement_requested import PlacementRequested
from app.domains.reception.events.student_admitted import StudentAdmitted
from app.domains.reception.events.student_rejected import StudentRejected
from app.domains.reception.events.student_waitlisted import StudentWaitlisted
from app.domains.reception.value_objects.guardian_name import GuardianName
from app.domains.reception.value_objects.phone_number import PhoneNumber
from app.domains.reception.value_objects.student_age import StudentAge


class AdmissionDomainService(ABC):
    @abstractmethod
    def create_lead(
        self,
        school_id: str,
        first_name: str,
        last_name: str,
        guardian_name: GuardianName,
        phone_number: PhoneNumber,
        student_age: StudentAge,
        interested_programs: list[str] | None = None,
        notes: str | None = None,
        created_by: str | None = None,
    ) -> tuple[Lead, LeadCreated]: ...

    @abstractmethod
    def convert_lead_to_admission(
        self,
        lead: Lead,
        selected_programs: list[str],
        created_by: str | None = None,
    ) -> tuple[Admission, PlacementRequested]: ...

    @abstractmethod
    def assign_group(
        self,
        admission: Admission,
        group_id: str,
    ) -> Admission: ...

    @abstractmethod
    def admit_student(
        self,
        admission: Admission,
        student_id: str,
    ) -> tuple[Admission, StudentAdmitted]: ...

    @abstractmethod
    def waitlist_student(
        self,
        admission: Admission,
        reason: str | None = None,
    ) -> tuple[Admission, StudentWaitlisted]: ...

    @abstractmethod
    def reject_student(
        self,
        admission: Admission,
        reason: str,
    ) -> tuple[Admission, StudentRejected]: ...

    @abstractmethod
    def validate_duplicate_lead(
        self, school_id: str, phone_number: PhoneNumber
    ) -> None: ...
