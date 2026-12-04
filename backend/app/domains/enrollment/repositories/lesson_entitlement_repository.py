from abc import abstractmethod

from app.domains.enrollment.entities.lesson_entitlement import LessonEntitlement
from app.domains.shared.identifier import LessonEntitlementId
from app.domains.shared.repository import Repository


class LessonEntitlementRepository(Repository["LessonEntitlement"]):
    """Repository for LessonEntitlement — ADR-046 (RATIFIED).

    I-002 minimum scope: add, get, update, list by enrollment.
    ``get_by_enrollment_id`` supports SD-013/SD-014 scoping (entitlement
    is per subject enrollment, not student-global).
    """

    @abstractmethod
    def add(self, entitlement: LessonEntitlement) -> None: ...

    @abstractmethod
    def get_by_id(
        self, entitlement_id: LessonEntitlementId,
    ) -> LessonEntitlement | None: ...

    @abstractmethod
    def get_by_enrollment_id(
        self, enrollment_id: str,
    ) -> LessonEntitlement | None:
        """Return the entitlement for the given enrollment, or None.

        SD-013 / SD-014: entitlement is scoped to the relevant subject
        enrollment. One enrollment has at most one entitlement.
        """
        ...

    @abstractmethod
    def update(self, entitlement: LessonEntitlement) -> None: ...

    @abstractmethod
    def list_by_enrollment(self, enrollment_id: str) -> list[LessonEntitlement]:
        """List all entitlements for an enrollment (I-002: typically 0 or 1).

        Future scope may include carry-over or supplementary entitlements
        for the same enrollment.
        """
        ...
