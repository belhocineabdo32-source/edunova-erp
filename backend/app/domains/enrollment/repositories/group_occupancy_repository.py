from __future__ import annotations

from abc import ABC, abstractmethod


class GroupOccupancyRepository(ABC):
    """Occupied-seat count read port — CAP-04 (OD-G7).

    **Segregated from ``EnrollmentRepository`` on purpose**, following the
    CAP-01/CAP-02 precedent: the aggregate port is the ratified contract
    (ADR-029 §6.4/§9) and every implementor of it satisfies it today, so a
    bounded count read is declared here instead of widening a certified
    interface. ``SqlAlchemyEnrollmentRepository`` implements all three.

    The port lives in the Enrollment bounded context because ``enrollments``
    is the Enrollment aggregate's table and occupancy is a fact *about
    enrollments*, not a Group attribute: occupancy is **not** part of the
    Group aggregate and **not** part of ``GroupResponse`` (ADR-030 §
    "Occupancy", OD-G7). Capacity (``min_capacity``/``max_capacity``) stays a
    declaration; nothing here compares a count to it.
    """

    @abstractmethod
    def count_active_in_group(self, *, group_id: str) -> int:
        """How many seats in ``group_id`` are occupied, per OD-G7.

        A seat is occupied when — and only when — the enrollment's status is
        ``ACTIVE`` **and** its ``current_group_id`` is ``group_id``. So
        ``PAUSED``, ``PENDING``, ``WAITING_PLACEMENT``, ``WAITING_PAYMENT``
        and every terminal status do not occupy a seat, and a row is never
        counted because it merely carries a ``current_group_id``.

        This is deliberately **not** the non-terminal rule of ADR-029 §6.5
        (that one guards the student/subject uniqueness invariant), **not**
        ``TERMINAL_STORAGE_STATUSES``, and **not** an open
        ``enrollment_group_assignments`` row (``ended_at IS NULL``): those are
        the four reinterpretations OD-G7 forbids.

        Tenant scope is the repository's, never the caller's input (ADR-027 /
        ID-008A F4), so a ``group_id`` belonging to another tenant counts 0
        rather than confirming that it exists. The count is resolved by SQL
        ``COUNT`` — an unknown or empty group is ``0``, never an error.
        """
        ...
