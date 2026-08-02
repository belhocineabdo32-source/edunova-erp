from __future__ import annotations

from app.application.query import Query


class GetGroupByIdQuery(Query):
    def __init__(self, group_id: str) -> None:
        self.group_id = group_id


class ListGroupsQuery(Query):
    pass


class ListGroupsByStatusQuery(Query):
    def __init__(self, status: str) -> None:
        self.status = status
