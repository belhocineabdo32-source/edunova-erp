from dataclasses import dataclass

from app.application.query import Query
from app.domains.shared.identifier import GroupId


@dataclass(frozen=True)
class GetGroupByIdQuery(Query):
    group_id: GroupId


@dataclass(frozen=True)
class ListGroupsQuery(Query):
    pass
