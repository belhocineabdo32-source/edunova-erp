from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import delete, insert, or_, select, update
from sqlalchemy.orm import Session

from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.identifiers import RoleAssignmentId
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
)
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import RoleId, UserId
from app.infrastructure.persistence.identity.role_assignment_mapper import (
    role_assignment_to_row,
    row_to_role_assignment,
)
from app.infrastructure.persistence.identity.tables import (
    identity_role_assignments_table,
)


class SqlAlchemyRoleAssignmentRepository(IRoleAssignmentRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> RoleAssignmentId:
        return RoleAssignmentId(str(uuid4()))

    def add(self, assignment: RoleAssignment) -> None:
        self._session.execute(
            insert(identity_role_assignments_table).values(
                **role_assignment_to_row(assignment)
            )
        )

    def get(self, assignment_id: str) -> RoleAssignment | None:
        return self._load_assignment(assignment_id)

    def get_by_id(self, assignment_id: RoleAssignmentId) -> RoleAssignment | None:
        return self._load_assignment(str(assignment_id))

    def exists_by_id(self, id: RoleAssignmentId) -> bool:
        return self._exists_by_column("id", str(id))

    def list_by_user(self, user_id: UserId) -> list[RoleAssignment]:
        rows = self._session.execute(
            select(identity_role_assignments_table)
            .where(identity_role_assignments_table.c.user_id == str(user_id))
            .order_by(identity_role_assignments_table.c.created_at)
        ).mappings().all()
        return [row_to_role_assignment(row) for row in rows]

    def list_active_by_user(self, user_id: UserId) -> list[RoleAssignment]:
        query = self._active_query().where(
            identity_role_assignments_table.c.user_id == str(user_id)
        )
        rows = self._session.execute(
            query.order_by(identity_role_assignments_table.c.created_at)
        ).mappings().all()
        return [row_to_role_assignment(row) for row in rows]

    def list_active_by_user_and_tenant(
        self, user_id: UserId, tenant_id: str
    ) -> list[RoleAssignment]:
        """Active assignments for *user_id* within *tenant_id*.

        Global (``tenant_id IS NULL``) assignments are included so system-role
        memberships span all tenants (ADR-027 §4, BR-AUTHZ-07).
        """
        query = self._active_query().where(
            identity_role_assignments_table.c.user_id == str(user_id),
            or_(
                identity_role_assignments_table.c.tenant_id == tenant_id,
                identity_role_assignments_table.c.tenant_id.is_(None),
            ),
        )
        rows = self._session.execute(
            query.order_by(identity_role_assignments_table.c.created_at)
        ).mappings().all()
        return [row_to_role_assignment(row) for row in rows]

    def exists_active_by_user_and_role(self, user_id: UserId, role_id: RoleId) -> bool:
        query = self._active_query().where(
            identity_role_assignments_table.c.user_id == str(user_id),
            identity_role_assignments_table.c.role_id == str(role_id),
        )
        return self._session.execute(query).first() is not None

    def update(self, assignment: RoleAssignment) -> None:
        expected_version = assignment._base_token.version
        result = self._session.execute(
            update(identity_role_assignments_table)
            .where(identity_role_assignments_table.c.id == str(assignment.id))
            .where(identity_role_assignments_table.c.version == expected_version)
            .values(**role_assignment_to_row(assignment))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="RoleAssignment",
                detail=f"RoleAssignment {assignment.id} was modified by another transaction",
            )

    def remove(self, assignment: RoleAssignment) -> None:
        self._session.execute(
            delete(identity_role_assignments_table).where(
                identity_role_assignments_table.c.id == str(assignment.id)
            )
        )

    def exists(self, **filters: object) -> bool:
        query = select(identity_role_assignments_table.c.id)
        for key, value in filters.items():
            column = getattr(identity_role_assignments_table.c, key, None)
            if column is None:
                raise ValueError(f"Unknown filter column: {key}")
            query = query.where(column == value)
        return self._session.execute(query).first() is not None

    def _load_assignment(self, assignment_id: str) -> RoleAssignment | None:
        row = self._session.execute(
            select(identity_role_assignments_table).where(
                identity_role_assignments_table.c.id == assignment_id
            )
        ).mappings().one_or_none()
        return row_to_role_assignment(row) if row is not None else None

    def _active_query(self):
        now = datetime.now(timezone.utc)
        return (
            select(identity_role_assignments_table)
            .where(identity_role_assignments_table.c.revoked_at.is_(None))
            .where(
                or_(
                    identity_role_assignments_table.c.valid_from.is_(None),
                    identity_role_assignments_table.c.valid_from <= now,
                )
            )
            .where(
                or_(
                    identity_role_assignments_table.c.valid_until.is_(None),
                    identity_role_assignments_table.c.valid_until >= now,
                )
            )
        )

    def _exists_by_column(self, column_name: str, value: str) -> bool:
        column = getattr(identity_role_assignments_table.c, column_name)
        return self._session.execute(select(column).where(column == value)).first() is not None
