from __future__ import annotations

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.domains.identity.entities.role import Role
from app.domains.identity.repositories.identity_repositories import IRoleRepository
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import RoleId
from app.infrastructure.persistence.identity.tables import (
    identity_role_permissions_table,
    identity_roles_table,
)


def make_role(name: str = "registrar") -> Role:
    role = Role.create(name=name, description="Admissions registrar")
    role.add_permission(PermissionCode(value="admission.read"))
    return role


class TestSqlAlchemyRoleRepository:
    def test_implements_repository_contract(self, role_repo):
        assert isinstance(role_repo, IRoleRepository)

    def test_add_load_and_query_permissions(self, role_repo, session):
        role = make_role()
        role_repo.add(role)
        session.flush()

        loaded = role_repo.get_by_id(role.id)

        assert loaded is not None
        assert loaded.permissions == [PermissionCode(value="admission.read")]
        assert role_repo.get(str(role.id)).id == role.id
        assert role_repo.get_by_name("registrar").id == role.id
        assert role_repo.exists_by_id(role.id) is True
        assert role_repo.exists_by_name("registrar") is True
        assert role_repo.exists(name="registrar") is True
        assert [item.id for item in role_repo.list_by_permission(PermissionCode(value="admission.read"))] == [role.id]

    def test_update_permissions_and_detects_concurrency_conflict(self, role_repo, session):
        role = make_role()
        role_repo.add(role)
        session.flush()

        first = role_repo.get_by_id(role.id)
        second = role_repo.get_by_id(role.id)
        assert first is not None and second is not None
        first.add_permission(PermissionCode(value="admission.update"))
        role_repo.update(first)
        session.flush()

        reloaded = role_repo.get_by_id(role.id)
        assert reloaded is not None
        assert reloaded.version == 3
        assert {str(code) for code in reloaded.permissions} == {
            "admission.read",
            "admission.update",
        }

        second.add_permission(PermissionCode(value="admission.delete"))
        with pytest.raises(ConflictError):
            role_repo.update(second)

    def test_unique_name_constraint(self, role_repo, session):
        role = make_role()
        role_repo.add(role)
        session.commit()

        with pytest.raises(IntegrityError):
            role_repo.add(make_role())

        session.rollback()
        assert role_repo.get_by_name("registrar") is not None

    def test_database_cascade_deletes_permissions(self, role_repo, session):
        role = make_role()
        role_repo.add(role)
        session.flush()

        session.execute(
            delete(identity_roles_table).where(identity_roles_table.c.id == str(role.id))
        )
        session.flush()

        assert session.execute(select(identity_role_permissions_table.c.role_id)).all() == []

    def test_remove_deletes_permissions(self, role_repo, session):
        role = make_role()
        role_repo.add(role)
        session.flush()

        role_repo.remove(role)
        session.flush()

        assert role_repo.get_by_id(role.id) is None
        assert session.execute(select(identity_role_permissions_table.c.role_id)).all() == []

    def test_list_all_returns_roles_in_name_order(self, role_repo, session):
        for name in ("b_role", "a_role", "c_role"):
            role_repo.add(Role.create(name=name))
        session.flush()

        assert [role.name for role in role_repo.list_all()] == ["a_role", "b_role", "c_role"]

    def test_list_all_returns_empty_when_no_roles(self, role_repo):
        assert role_repo.list_all() == []


class TestListByIds:
    """Batched role loading — the query-bound primitive for ID-007 resolution."""

    def test_batch_loads_roles_with_permissions(self, role_repo, session):
        first = Role.create(name="a_role")
        first.add_permission(PermissionCode(value="admission.read"))
        first.add_permission(PermissionCode(value="admission.update"))
        second = Role.create(name="b_role")
        second.add_permission(PermissionCode(value="finance.view_invoice"))
        role_repo.add(first)
        role_repo.add(second)
        session.flush()

        result = role_repo.list_by_ids([first.id, second.id])

        assert [role.id for role in result] == [first.id, second.id]
        assert [str(code) for code in result[0].permissions] == [
            "admission.read",
            "admission.update",
        ]
        assert [str(code) for code in result[1].permissions] == [
            "finance.view_invoice"
        ]

    def test_empty_input_returns_no_queries(self, role_repo):
        assert role_repo.list_by_ids([]) == []

    def test_skips_missing_ids_and_preserves_order(self, role_repo, session):
        role = Role.create(name="c_role")
        role_repo.add(role)
        session.flush()

        result = role_repo.list_by_ids([role.id, RoleId("missing-role")])

        assert [r.id for r in result] == [role.id]
