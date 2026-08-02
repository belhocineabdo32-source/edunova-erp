from __future__ import annotations

from collections.abc import Collection
from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.identity.entities.role import Role
from app.domains.identity.repositories.identity_repositories import IRoleRepository
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import RoleId
from app.infrastructure.persistence.identity.role_mapper import (
    role_permission_to_row,
    role_to_row,
    row_to_role,
)
from app.infrastructure.persistence.identity.tables import (
    identity_role_permissions_table,
    identity_roles_table,
)


class SqlAlchemyRoleRepository(IRoleRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> RoleId:
        return RoleId(str(uuid4()))

    def add(self, role: Role) -> None:
        self._session.execute(insert(identity_roles_table).values(**role_to_row(role)))
        self._save_permissions(role)

    def get(self, role_id: str) -> Role | None:
        return self._load_role(role_id)

    def get_by_id(self, role_id: RoleId) -> Role | None:
        return self._load_role(str(role_id))

    def exists_by_id(self, id: RoleId) -> bool:
        return self._exists_by_column("id", str(id))

    def get_by_name(self, name: str) -> Role | None:
        row = self._session.execute(
            select(identity_roles_table).where(identity_roles_table.c.name == name)
        ).mappings().one_or_none()
        return self._load_role(row["id"]) if row is not None else None

    def exists_by_name(self, name: str) -> bool:
        return self._exists_by_column("name", name)

    def list_all(self) -> list[Role]:
        role_ids = self._session.execute(
            select(identity_roles_table.c.id).order_by(identity_roles_table.c.name)
        ).scalars().all()
        return [role for role_id in role_ids if (role := self._load_role(role_id))]

    def list_by_permission(self, code: PermissionCode) -> list[Role]:
        role_ids = self._session.execute(
            select(identity_role_permissions_table.c.role_id)
            .where(identity_role_permissions_table.c.permission_code == str(code))
            .order_by(identity_role_permissions_table.c.role_id)
        ).scalars().all()
        return [role for role_id in role_ids if (role := self._load_role(role_id))]

    def list_by_ids(self, role_ids: Collection[RoleId]) -> list[Role]:
        """Batch-load roles with their permissions (2 bounded queries, no N+1).

        Query 1 loads every role row via ``id IN (...)\"; query 2 loads all
        permission rows for that batch; roles are reconstructed in memory.
        Returns roles in id order, skipping ids that do not exist.
        """
        if not role_ids:
            return []
        string_ids = [str(role_id) for role_id in role_ids]
        role_rows = self._session.execute(
            select(identity_roles_table).where(
                identity_roles_table.c.id.in_(string_ids)
            )
        ).mappings().all()
        if not role_rows:
            return []

        permission_rows = self._session.execute(
            select(
                identity_role_permissions_table.c.role_id,
                identity_role_permissions_table.c.permission_code,
            )
            .where(identity_role_permissions_table.c.role_id.in_(string_ids))
            .order_by(identity_role_permissions_table.c.permission_code)
        ).mappings().all()
        permissions_by_role: dict[str, list[str]] = {}
        for row in permission_rows:
            permissions_by_role.setdefault(row["role_id"], []).append(
                row["permission_code"]
            )

        roles_by_id = {
            row["id"]: row_to_role(row, permissions_by_role.get(row["id"], []))
            for row in role_rows
        }
        return [roles_by_id[role_id] for role_id in string_ids if role_id in roles_by_id]

    def update(self, role: Role) -> None:
        expected_version = role._base_token.version
        result = self._session.execute(
            update(identity_roles_table)
            .where(identity_roles_table.c.id == str(role.id))
            .where(identity_roles_table.c.version == expected_version)
            .values(**role_to_row(role))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Role",
                detail=f"Role {role.id} was modified by another transaction",
            )
        self._delete_permissions(str(role.id))
        self._save_permissions(role)

    def remove(self, role: Role) -> None:
        self._delete_permissions(str(role.id))
        self._session.execute(
            delete(identity_roles_table).where(identity_roles_table.c.id == str(role.id))
        )

    def exists(self, **filters: object) -> bool:
        query = select(identity_roles_table.c.id)
        for key, value in filters.items():
            column = getattr(identity_roles_table.c, key, None)
            if column is None:
                raise ValueError(f"Unknown filter column: {key}")
            query = query.where(column == value)
        return self._session.execute(query).first() is not None

    def _load_role(self, role_id: str) -> Role | None:
        row = self._session.execute(
            select(identity_roles_table).where(identity_roles_table.c.id == role_id)
        ).mappings().one_or_none()
        if row is None:
            return None
        permission_codes = self._session.execute(
            select(identity_role_permissions_table.c.permission_code)
            .where(identity_role_permissions_table.c.role_id == role_id)
            .order_by(identity_role_permissions_table.c.permission_code)
        ).scalars().all()
        return row_to_role(row, list(permission_codes))

    def _save_permissions(self, role: Role) -> None:
        for code in role.permissions:
            self._session.execute(
                insert(identity_role_permissions_table).values(
                    **role_permission_to_row(str(role.id), code)
                )
            )

    def _delete_permissions(self, role_id: str) -> None:
        self._session.execute(
            delete(identity_role_permissions_table).where(
                identity_role_permissions_table.c.role_id == role_id
            )
        )

    def _exists_by_column(self, column_name: str, value: str) -> bool:
        column = getattr(identity_roles_table.c, column_name)
        return self._session.execute(select(column).where(column == value)).first() is not None
