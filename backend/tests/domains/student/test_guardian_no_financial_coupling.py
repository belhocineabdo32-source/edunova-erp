"""ACT-26 — **the mandatory OD-8 absence test** (plan ACT-26 field 11,
ADR-037 §18.7 / §18.8 Amendment A1).

§18.7 is the ruling this test polices, and it is a prohibition:

    "The party model ships with **no payer field, no family invoice, no
    discount hook** — anywhere. Not on ``guardians``, not on
    ``student_guardians``, not on ``students``, not in the API, not in a DTO,
    not nullable 'for later'."

It discharges §16.2 blocker 1 **only**: family billing and the sibling
discount remain NOT_DECIDED (GD-12, E-14, OD-8, GOV-10). Plan ACT-26 field 11
therefore makes a test of that absence mandatory — the one test this act may
not ship without.

Every other ACT-26 suite asserts a shape: the columns that exist, the routes
that exist, the events that exist. This one asserts that whole *categories* of
code are absent from the source, by walking the AST of every guardian module
and every guardian member of the shared modules and checking that no identifier
names a payer, a bill, an account, a balance, a discount, a family, a
household, a dedup rule, a guardian ranking or a portal.

Identifiers, not prose: the source files discuss these prohibitions at length
in their docstrings and comments, which is exactly where the words *should*
appear. Docstrings are skipped and ``#`` comments never reach the AST, so what
remains is the code itself.

Scope is by name — every top-level class or function whose name contains
"guardian", "sibling" or "link", plus the guardian-only modules whole. A tenth
handler or a third table added later is picked up automatically, with no list
here to remember to update.

Design copied deliberately from ``tests/domains/admission/
test_placement_no_derivation.py`` (ACT-24's equivalent negative test).
"""

from __future__ import annotations

import ast
import pathlib

import pytest

_BACKEND = pathlib.Path(__file__).resolve().parent.parent.parent.parent

# Modules that exist only for ACT-26 — scanned whole.
GUARDIAN_ONLY_MODULES = (
    "app/domains/student/entities/guardian.py",
    "app/domains/student/entities/student_guardian.py",
    "app/domains/student/value_objects/guardian_relationship.py",
    "app/domains/student/repositories/guardian_repository.py",
    "app/domains/student/repositories/student_guardian_repository.py",
    "app/domains/student/events/guardian_registered.py",
    "app/domains/student/events/guardian_updated.py",
    "app/domains/student/events/guardian_linked_to_student.py",
    "app/domains/student/events/guardian_unlinked_from_student.py",
    "app/infrastructure/persistence/student/guardian_tables.py",
    "app/infrastructure/persistence/student/guardian_mapper.py",
    "app/infrastructure/persistence/student/student_guardian_mapper.py",
    "app/infrastructure/persistence/student/guardian_repository.py",
    "app/infrastructure/persistence/student/student_guardian_repository.py",
    "app/schemas/guardian.py",
    "alembic/versions/a7b8c9d0e1f2_act26_guardian_identity_and_link.py",
)

# Shared modules — only the ACT-26 members are scanned, selected by name.
SHARED_MODULES = (
    "app/domains/student/identifiers.py",
    "app/application/student/commands.py",
    "app/application/student/queries.py",
    "app/application/student/dtos.py",
    "app/application/student/handlers.py",
    "app/api/v1/students.py",
)

# §18.7 (the financial prohibition — OD-8 in terms), §18.6 (no family object;
# siblings derived, never stored), §18.8 (forbidden vocabulary) and §18.10
# items 1, 4 and 7 (no dedup/merge, no ranking, no portal). Substrings,
# lowercased. Plan ACT-26 field 11 names the first nine explicitly.
FORBIDDEN = (
    # --- §18.7 / OD-8: the mandatory nine -------------------------------
    "payer",
    "billing",
    "account",
    "balance",
    "discount",
    "family",
    "household",
    # --- §18.7 again: nothing financial reaches this act at all ---------
    "invoice",
    "fee",
    "price",
    "amount",
    "currency",
    "payment",
    "charge",
    # --- §18.10 item 1: no dedup, matching or merge ---------------------
    "merge",
    "dedup",
    "duplicate",
    "normali",
    "fuzzy",
    "similar",
    # --- §18.10 item 4: no ranking, emergency contact or pickup --------
    "primary",
    "emergency",
    "pick_up",
    "pickup",
    "custody",
    # --- §18.8: names that stay forbidden ------------------------------
    "parent",
    "party",
    "parties",
    "portal",
    "sibling_count",
    "cached_sibling",
    "sibling_group",
    "siblings_table",
)

# ``primary_key`` is SQLAlchemy's column flag and contains "primary"; it is
# named here rather than dropped from FORBIDDEN so that a real
# ``primary_guardian_id`` or ``is_primary`` is still caught. ``parent`` is in
# FORBIDDEN because §18.8 keeps ``Parent``/``parents``/``ParentStudent``
# forbidden, and ``parent`` also appears in ``pathlib``'s own accessor, which is
# why that one is allowed too.
ALLOWED_IDENTIFIERS = {"primary_key", "parent", "parents"}


def _module_tree(relative_path: str) -> ast.Module:
    path = _BACKEND / relative_path
    assert path.is_file(), path
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _strip_docstrings(node: ast.AST) -> None:
    """Drop every docstring in the subtree — the prohibitions are documented in
    prose, and the prose is not what this test polices."""
    for child in ast.walk(node):
        if isinstance(
            child,
            (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef),
        ):
            body = child.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                child.body = body[1:]


def _identifiers(node: ast.AST) -> set[str]:
    """Every name the code itself uses: definitions, references, attributes,
    keyword arguments, parameters and aliases."""
    names: set[str] = set()
    for child in ast.walk(node):
        if isinstance(
            child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            names.add(child.name)
        elif isinstance(child, ast.Name):
            names.add(child.id)
        elif isinstance(child, ast.Attribute):
            names.add(child.attr)
        elif isinstance(child, ast.keyword) and child.arg:
            names.add(child.arg)
        elif isinstance(child, ast.arg):
            names.add(child.arg)
        elif isinstance(child, ast.alias):
            names.add(child.asname or child.name.rsplit(".", 1)[-1])
    return names


def _guardian_members(tree: ast.Module) -> list[ast.stmt]:
    """ACT-26's own members of a shared module. "link" is in the predicate
    because the association's helpers are named for the link, not for the
    guardian (``_link_repo``, ``UnlinkGuardianFromStudentCommand``)."""
    return [
        node
        for node in tree.body
        if isinstance(
            node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        )
        and any(
            token in node.name.lower()
            for token in ("guardian", "sibling", "link")
        )
    ]


def _offending(names: set[str]) -> list[tuple[str, str]]:
    return [
        (name, term)
        for name in sorted(names)
        if name not in ALLOWED_IDENTIFIERS
        for term in FORBIDDEN
        if term in name.lower()
    ]


@pytest.mark.parametrize("relative_path", GUARDIAN_ONLY_MODULES)
def test_a_guardian_module_names_nothing_financial(relative_path) -> None:
    tree = _module_tree(relative_path)
    _strip_docstrings(tree)
    assert _offending(_identifiers(tree)) == [], relative_path


@pytest.mark.parametrize("relative_path", SHARED_MODULES)
def test_the_guardian_members_of_a_shared_module_name_nothing_financial(
    relative_path,
) -> None:
    """The shared modules hold other acts' code — a student handler, an
    enrollment schema — so only members whose own name says guardian, sibling
    or link are scanned. Within one of those, a single ``payer_id`` keyword or
    ``discount`` attribute would mean §18.7 had been breached at the exact
    layer where a "just nullable, for later" column is easiest to add."""
    tree = _module_tree(relative_path)
    members = _guardian_members(tree)
    assert members, relative_path
    for member in members:
        _strip_docstrings(member)
        assert _offending(_identifiers(member)) == [], (
            relative_path,
            member.name,
        )


def test_the_scan_would_catch_a_real_payer_field() -> None:
    """The tripwire's own tripwire. A scan that silently matched nothing would
    pass forever, so this proves the detector fires on the exact shapes §18.7
    and §18.10 forbid: a payer column, a family grouping, a discount hook, a
    balance, a merge command and a primary-guardian flag."""
    tree = ast.parse(
        "def link_guardian(payer_id, family_id, is_primary):\n"
        "    SIBLING_DISCOUNT_PERCENT = 10\n"
        "    account.balance = compute_invoice_amount()\n"
        "    return merge_guardians(payer_type='SELF')\n"
    )
    _strip_docstrings(tree)
    offending = _offending(_identifiers(tree))
    assert offending
    assert {term for _, term in offending} >= {
        "payer",
        "family",
        "primary",
        "discount",
        "account",
        "balance",
        "invoice",
        "amount",
        "merge",
    }


def test_no_guardian_port_offers_a_delete_or_a_merge() -> None:
    """§18.10 items 1 and 2 — the port is the layer where a later act would
    most plausibly add one.

    The **guardian** port has no ``remove``, no ``delete`` and no ``merge``:
    "No ``DELETE`` on ``guardians``, no cascade from ``students``, no orphan
    cleanup. An unlinked guardian row is retained", and there is no
    ``MergeGuardians`` command to implement.

    The **link** port has ``remove``, and only it — §18.5's "the only physical
    delete this amendment authorizes … it removes an *association*, never a
    person"."""
    from app.domains.student.repositories.guardian_repository import (
        GuardianRepository,
    )
    from app.domains.student.repositories.student_guardian_repository import (
        StudentGuardianRepository,
    )

    for forbidden in ("remove", "delete", "merge", "deduplicate", "match"):
        assert not hasattr(GuardianRepository, forbidden), forbidden

    assert hasattr(StudentGuardianRepository, "remove")
    assert not hasattr(StudentGuardianRepository, "merge")

def test_students_gains_no_guardian_reference_column() -> None:
    """§18.6 — ``parent_id``, ``guardian_id`` and ``family_id`` on ``students``
    are forbidden: "the link table is not one option among two, it is the only
    representable shape". The two free-text columns are retained untouched."""
    from app.infrastructure.persistence.student.student_tables import (
        students_table,
    )

    columns = set(students_table.c.keys())
    assert not (columns & {"parent_id", "guardian_id", "family_id", "household_id"})
    # Retained, unchanged, not deprecated (§18.6) — and never synchronised.
    assert {"guardian_name", "guardian_phone"} <= columns


def test_no_financial_column_on_either_guardian_table() -> None:
    """The persistence half of §18.7, asserted against the table objects
    themselves rather than the source text."""
    from app.infrastructure.persistence.student.guardian_tables import (
        guardians_table,
        student_guardians_table,
    )

    assert set(guardians_table.c.keys()) == {
        "id",
        "tenant_id",
        "school_id",
        "full_name",
        "full_name_ar",
        "phone",
        "version",
        "created_at",
        "updated_at",
    }
    assert set(student_guardians_table.c.keys()) == {
        "id",
        "tenant_id",
        "student_id",
        "guardian_id",
        "relationship",
        "version",
        "created_at",
        "updated_at",
        "created_by",
    }
    # R-9 names it: "no guardian machinery (email etc.)".
    assert "email" not in guardians_table.c.keys()


def test_no_sibling_or_family_table_exists_anywhere() -> None:
    """§18.6 — siblings are "a read over ``student_guardians`` … No ``Sibling``
    entity, no ``siblings`` table, no ``family_id``, no stored count, no cached
    sibling list."

    ``sibling_id`` as a *loop variable* inside the derivation is the read's own
    output and is not what is forbidden; a stored one would be. That is why
    FORBIDDEN names ``sibling_count``/``cached_sibling`` and this test looks for
    the tables and classes instead."""
    from app.infrastructure.persistence.student import guardian_tables
    from app.infrastructure.persistence.student import student_tables

    for module in (guardian_tables, student_tables):
        for name in dir(module):
            lowered = name.lower()
            assert "sibling" not in lowered, f"{module.__name__}.{name}"
            assert "family" not in lowered, f"{module.__name__}.{name}"
            assert "household" not in lowered, f"{module.__name__}.{name}"

    tables = set(guardian_tables.metadata.tables) | set(
        student_tables.metadata.tables
    )
    assert tables == {"guardians", "student_guardians", "students"}
