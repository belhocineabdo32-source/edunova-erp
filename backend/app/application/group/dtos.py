from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class GroupDTO:
    id: str
    tenant_id: str
    subject_id: str
    # D2 optional academic depth.
    program_id: str | None
    level_id: str | None
    code: str
    name: str
    branch: str | None
    min_capacity: int
    max_capacity: int
    status: str
    is_active: bool
    version: int
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None
    segment: str | None = None
    legacy_source_code: str | None = None
    # S4 (F-DP-03) — assigned logical book package (``entity_id``).
    book_package_id: str | None = None


@dataclass(frozen=True)
class GroupOccupancyDTO:
    """CAP-04 — the occupied-seat fact for one group (OD-G7).

    Deliberately two fields. ``occupied_count`` is the number of enrollments
    that are ``ACTIVE`` in this group and nothing else: it is not compared to
    ``max_capacity``, so there is no ``available_seats``, no ``capacity_status``,
    no percentage and no full/available state here. Capacity remains a
    declaration on the group; this is a separate fact, kept out of ``GroupDTO``
    because occupancy is not part of the Group aggregate (ADR-030).
    """

    group_id: str
    occupied_count: int
