from __future__ import annotations

from app.application.query import Query


class GetUserQuery(Query):
    def __init__(self, user_id: str) -> None:
        super().__init__()
        self.user_id = user_id


class GetUserByEmailQuery(Query):
    def __init__(self, email: str) -> None:
        super().__init__()
        self.email = email


class GetRoleQuery(Query):
    def __init__(self, role_id: str) -> None:
        super().__init__()
        self.role_id = role_id


class ListRolesQuery(Query):
    def __init__(self) -> None:
        super().__init__()


class ListUserRolesQuery(Query):
    def __init__(self, user_id: str) -> None:
        super().__init__()
        self.user_id = user_id


class ListUserSessionsQuery(Query):
    def __init__(self, user_id: str) -> None:
        super().__init__()
        self.user_id = user_id
