from dataclasses import dataclass

from app.application.query import Query
from app.domains.shared.identifier import GroupId


@dataclass(frozen=True)
class GetGroupByIdQuery(Query):
    group_id: GroupId


@dataclass(frozen=True)
class GetGroupOccupancyQuery(Query):
    """CAP-04 — how many seats of one group are occupied (OD-G7).

    One group per query, named explicitly: this read never scans other groups
    and takes no status argument, because the occupying status is fixed by
    OD-G7 (``ACTIVE``) and is not a caller choice.
    """

    group_id: GroupId


@dataclass(frozen=True)
class ListGroupsQuery(Query):
    """GET /groups, optionally narrowed to one academic path.

    ACT-29 (Enrollment V2): the enrolment desk needs the groups a given
    enrollment *could* join — same subject, same program, same level as the
    enrollment's own anchors. Every one of those three is already a column on
    the group (BCMP-003), so this narrows an existing read and invents no
    compatibility rule: capacity, schedule and teacher are NOT part of the
    filter, because "compatible" here means the academic path matches and
    nothing more.

    All three are optional and independent. Omitting them all is the list this
    query shipped with, so existing callers are unaffected.
    """

    subject_id: str | None = None
    program_id: str | None = None
    level_id: str | None = None
