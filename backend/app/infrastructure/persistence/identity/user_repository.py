from __future__ import annotations

from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.identity.entities.user import User
from app.domains.identity.repositories.identity_repositories import IUserRepository
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.username import Username
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import UserId
from app.infrastructure.persistence.identity.tables import (
    identity_credentials_table,
    identity_users_table,
)
from app.infrastructure.persistence.identity.user_mapper import (
    credential_to_row,
    row_to_credential,
    row_to_user,
    user_to_row,
)


class SqlAlchemyUserRepository(IUserRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> UserId:
        return UserId(str(uuid4()))

    def add(self, user: User) -> None:
        self._session.execute(insert(identity_users_table).values(**user_to_row(user)))
        self._save_credentials(user)

    def get(self, user_id: str) -> User | None:
        return self._load_user(user_id)

    def get_by_id(self, user_id: UserId) -> User | None:
        return self._load_user(str(user_id))

    def exists_by_id(self, id: UserId) -> bool:
        return self._exists_by_column("id", str(id))

    def get_by_email(self, email: Email) -> User | None:
        row = self._session.execute(
            select(identity_users_table).where(identity_users_table.c.email == str(email))
        ).mappings().one_or_none()
        return self._load_user(row["id"]) if row is not None else None

    def get_by_username(self, username: Username) -> User | None:
        row = self._session.execute(
            select(identity_users_table).where(identity_users_table.c.username == str(username))
        ).mappings().one_or_none()
        return self._load_user(row["id"]) if row is not None else None

    def exists_by_email(self, email: Email) -> bool:
        return self._exists_by_column("email", str(email))

    def exists_by_username(self, username: Username) -> bool:
        return self._exists_by_column("username", str(username))

    def update(self, user: User) -> None:
        expected_version = user._base_token.version
        result = self._session.execute(
            update(identity_users_table)
            .where(identity_users_table.c.id == str(user.id))
            .where(identity_users_table.c.version == expected_version)
            .values(**user_to_row(user))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="User",
                detail=f"User {user.id} was modified by another transaction",
            )
        self._delete_credentials(str(user.id))
        self._save_credentials(user)

    def remove(self, user: User) -> None:
        self._delete_credentials(str(user.id))
        self._session.execute(
            delete(identity_users_table).where(identity_users_table.c.id == str(user.id))
        )

    def exists(self, **filters: object) -> bool:
        query = select(identity_users_table.c.id)
        for key, value in filters.items():
            column = getattr(identity_users_table.c, key, None)
            if column is None:
                raise ValueError(f"Unknown filter column: {key}")
            query = query.where(column == value)
        return self._session.execute(query).first() is not None

    def _load_user(self, user_id: str) -> User | None:
        row = self._session.execute(
            select(identity_users_table).where(identity_users_table.c.id == user_id)
        ).mappings().one_or_none()
        if row is None:
            return None
        credential_rows = self._session.execute(
            select(identity_credentials_table)
            .where(identity_credentials_table.c.user_id == user_id)
            .order_by(identity_credentials_table.c.password_changed_at)
        ).mappings().all()
        return row_to_user(row, [row_to_credential(item) for item in credential_rows])

    def _save_credentials(self, user: User) -> None:
        for credential in user.credentials:
            self._session.execute(
                insert(identity_credentials_table).values(
                    **credential_to_row(credential, str(user.id))
                )
            )

    def _delete_credentials(self, user_id: str) -> None:
        self._session.execute(
            delete(identity_credentials_table).where(
                identity_credentials_table.c.user_id == user_id
            )
        )

    def _exists_by_column(self, column_name: str, value: str) -> bool:
        column = getattr(identity_users_table.c, column_name)
        return self._session.execute(select(column).where(column == value)).first() is not None
