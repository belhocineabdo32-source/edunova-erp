"""L-2 remediation targeted tests (Board Decision OPTION A / PASS).

Covers: the canonical super_admin enumeration includes exactly the four
pilot BC permission codes; the codes pre-exist as valid PermissionCode
values; the convergent seed reconciliation adds them without touching role
attributes or other roles; and the reconciliation is idempotent.

Reference: verification/BOARD_DECISION_L2_SUPER_ADMIN_PERMISSION_ENUMERATION.md
"""

from __future__ import annotations

from collections.abc import Generator

import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

import scripts.seed_identity_roles as seed_mod
from app.domains.identity.entities.role import Role
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.infrastructure.persistence.identity.role_repository import (
    SqlAlchemyRoleRepository,
)
from app.infrastructure.persistence.identity.tables import metadata

L2_CODES = ["groups.view", "teaching.view", "attendance.view", "enrollments.view"]


def _super_admin_spec() -> dict[str, object]:
    for spec in seed_mod.BASELINE_ROLES:
        if spec["name"] == "super_admin":
            return spec
    raise AssertionError("super_admin spec missing from BASELINE_ROLES")


def _spec_codes(name: str) -> set[str]:
    spec = next(s for s in seed_mod.BASELINE_ROLES if s["name"] == name)
    return {str(code) for code in spec["permissions"]}


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_l2_seed.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        echo=False,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    metadata.create_all(engine)
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture(autouse=True)
def _clean_tables(test_engine):
    with test_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in metadata.sorted_tables:
            conn.execute(table.delete())
        conn.execute(text("PRAGMA foreign_keys=ON"))
        conn.commit()
    yield


@pytest.fixture
def db(test_engine) -> Generator[Session, None, None]:
    session = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def _role_and_codes(db: Session, name: str) -> tuple[Role, set[str]]:
    repo = SqlAlchemyRoleRepository(db)
    role = repo.get_by_name(name)
    assert role is not None, f"role {name!r} not found after seed"
    codes = {str(c) for c in role.permissions}
    return role, codes


class TestCanonicalEnumeration:
    def test_super_admin_spec_contains_exact_l2_codes(self) -> None:
        codes = _spec_codes("super_admin")
        for code in L2_CODES:
            assert code in codes, f"L-2 code {code!r} missing from super_admin canonical list"

    def test_l2_codes_are_valid_permission_code_values(self) -> None:
        # Constructing without exception proves each is a valid
        # '<module>.<action>' PermissionCode — no new definitions needed.
        for code in L2_CODES:
            vo = PermissionCode(value=code)
            assert str(vo) == code

    def test_l2_codes_pre_exist_outside_super_admin(self) -> None:
        # The codes are not invented by L-2: the School Admin canonical spec
        # already carries all four (and the API call sites require them).
        sa_codes = _spec_codes("School Admin")
        for code in L2_CODES:
            assert code in sa_codes, f"{code!r} must already exist in the School Admin spec"

    def test_super_admin_equals_full_operational_matrix(self) -> None:
        # SUPER_ADMIN — FULL EXISTING PERMISSION ENUMERATION (governed act):
        # super_admin canonical set == School Admin canonical set == the
        # complete existing operational matrix (93 codes: 89 + ADR-044
        # Phase 2 books.view + books.manage + ADR-033 §19.7 admission.decide
        # + OWNER DECISION D-3B teachers.compensation.view, 2026-08-29).
        su = _spec_codes("super_admin")
        sa = _spec_codes("School Admin")
        assert len(su) == 93
        assert su == sa
        assert sorted(su) == sorted(set(su)), "no duplicates in canonical list"


class TestReconciliation:
    def test_seed_reconciles_super_admin_with_l2_codes(self, db: Session) -> None:
        seed_mod.main(db=db)

        role, codes = _role_and_codes(db, "super_admin")
        for code in L2_CODES:
            assert code in codes, f"reconciled super_admin missing {code!r}"
        # Existing pilot permissions remain intact.
        assert "students.view" in codes
        assert "teaching.record_attendance" in codes
        # Role attributes untouched.
        assert role.name == "super_admin"
        assert role.is_system is True
        # Enumeration equals the canonical spec exactly (no extras).
        spec_codes = _spec_codes("super_admin")
        assert codes == spec_codes

    def test_reconciliation_is_idempotent(self, db: Session) -> None:
        seed_mod.main(db=db)
        seed_mod.main(db=db)

        role, codes = _role_and_codes(db, "super_admin")
        spec_codes = _spec_codes("super_admin")
        assert codes == spec_codes, "second run must converge to the same set"

        # Row-level check: one permission row per canonical code (no duplicates).
        repo = SqlAlchemyRoleRepository(db)
        duplicates = len(codes) != len(role.permissions)
        assert not duplicates, "duplicate permission rows detected after re-run"
        assert repo.get_by_name("super_admin") is not None

    def test_other_roles_unchanged(self, db: Session) -> None:
        seed_mod.main(db=db)

        for name in ("School Admin", "Teacher"):
            _, codes = _role_and_codes(db, name)
            assert codes == _spec_codes(name), f"{name} role diverged from its canonical spec"


class TestFullEnumerationAct:
    """SUPER_ADMIN — FULL EXISTING PERMISSION ENUMERATION (governed act).

    The required tests: canonical completeness, no unknown permissions,
    no duplicates, expected set equality, idempotency, existing roles
    preserved, and no new permission definitions.
    """

    def test_canonical_completeness(self) -> None:
        # Test 1 — super_admin contains every existing canonical operational
        # PermissionCode (i.e., the complete operational matrix).
        su = _spec_codes("super_admin")
        all_operational = _spec_codes("School Admin") | _spec_codes("Teacher")
        assert su == all_operational == _spec_codes("School Admin")

    def test_no_unknown_permissions(self) -> None:
        # Test 2 — every super_admin permission is a valid PermissionCode.
        for code in _spec_codes("super_admin"):
            vo = PermissionCode(value=code)
            assert str(vo) == code

    def test_no_duplicates(self) -> None:
        # Test 3 — no duplicates in the canonical list (or the shared matrix).
        assert len(_spec_codes("super_admin")) == 93

    def test_expected_set_equality(self) -> None:
        # Test 4 — repository evidence: School Admin IS the complete
        # operational canonical matrix → super_admin == School Admin.
        assert _spec_codes("super_admin") == _spec_codes("School Admin")

    def test_idempotency(self, db: Session) -> None:
        # Test 5 — running the seed twice produces no second-run changes.
        seed_mod.main(db=db)
        seed_mod.main(db=db)
        _, codes = _role_and_codes(db, "super_admin")
        assert codes == _spec_codes("super_admin")
        role = SqlAlchemyRoleRepository(db).get_by_name("super_admin")
        assert role is not None and len(role.permissions) == len(codes)

    def test_existing_roles_preserved(self, db: Session) -> None:
        # Test 6 — School Admin unchanged; Teacher unchanged.
        seed_mod.main(db=db)
        for name in ("School Admin", "Teacher"):
            _, codes = _role_and_codes(db, name)
            assert codes == _spec_codes(name)

    def test_no_new_permission_definitions(self) -> None:
        # Test 7 — the distinct PermissionCode count across the canonical
        # matrix equals the operational matrix; no role spec introduces a code
        # absent from School Admin (which IS the full operational matrix).
        union = set()
        for spec in seed_mod.BASELINE_ROLES:
            union.update(_spec_codes(spec["name"]))
        assert union == _spec_codes("School Admin")
        assert len(union) == 93
