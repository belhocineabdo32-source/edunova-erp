from __future__ import annotations

from app.application.query import Query


class GetAdmissionRequestByIdQuery(Query):
    def __init__(self, request_id: str) -> None:
        self.request_id = request_id


class ListAdmissionRequestsQuery(Query):
    pass


class ListAdmissionRequestsByStatusQuery(Query):
    def __init__(self, status: str) -> None:
        self.status = status
