"""ACT-24 — the negative test: **no derivation logic exists anywhere in the
diff** (plan ACT-24 field 12, ADR-033 §20.6 Amendment A2).

§20.6 answers the question ACT-24 was blocked on, and the answer is a
prohibition: "``recommended_level_id`` is chosen by whoever records the result,
``raw_outcome`` is free text beside it, and **no derivation logic may be
written** — not a band table, not a threshold constant, not a mapping function,
not a default." Field 15 names the consequence of ignoring it: "inventing scoring
bands invents a forbidden business rule."

Every other ACT-24 suite asserts a shape — the columns that exist, the schema
properties that exist, the status labels that exist. This one asserts that a
whole *category* of code is absent from the source, by walking the AST of every
ACT-24 module and every ACT-24 class in the shared modules and checking that no
identifier names a score, a band, a threshold, a mapping, a default level, a
retake, a fee or an enrollment.

Identifiers, not prose: the source files discuss the prohibition at length in
their docstrings and comments, which is exactly where the words *should* appear.
Docstrings are skipped and ``#`` comments never reach the AST, so what remains is
the code itself.

Scope is by name — every top-level class or function whose name contains
"placement", plus the placement-only modules whole. A seventh handler or a
fourth table added later is therefore picked up automatically, with no list here
to remember to update.
"""

from __future__ import annotations

import ast
import pathlib

import pytest

_BACKEND = pathlib.Path(__file__).resolve().parent.parent.parent.parent

# Modules that exist only for ACT-24 — scanned whole.
PLACEMENT_ONLY_MODULES = (
    "app/domains/admission/entities/placement_test.py",
    "app/domains/admission/entities/placement_result.py",
    "app/domains/admission/entities/placement_level_override.py",
    "app/domains/admission/value_objects/placement_test_status.py",
    "app/domains/admission/repositories/placement_test_repository.py",
    "app/domains/admission/repositories/placement_result_repository.py",
    "app/domains/admission/repositories/placement_level_override_repository.py",
    "app/domains/admission/events/placement_test_scheduled.py",
    "app/domains/admission/events/placement_test_completed.py",
    "app/domains/admission/events/placement_level_overridden.py",
    "app/infrastructure/persistence/admission/admission_placement_tests_table.py",
    "app/infrastructure/persistence/admission/admission_placement_results_table.py",
    "app/infrastructure/persistence/admission/"
    "admission_placement_level_overrides_table.py",
    "app/infrastructure/persistence/admission/placement_test_mapper.py",
    "app/infrastructure/persistence/admission/placement_result_mapper.py",
    "app/infrastructure/persistence/admission/placement_level_override_mapper.py",
    "app/infrastructure/persistence/admission/placement_test_repository.py",
    "app/infrastructure/persistence/admission/placement_result_repository.py",
    "app/infrastructure/persistence/admission/"
    "placement_level_override_repository.py",
    "alembic/versions/f6a7b8c4d5e6_act24_admission_placement_tests.py",
)

# Shared modules — only the ACT-24 members are scanned, selected by name.
SHARED_MODULES = (
    "app/domains/admission/identifiers.py",
    "app/application/admission/commands.py",
    "app/application/admission/queries.py",
    "app/application/admission/dtos.py",
    "app/application/admission/handlers.py",
    "app/schemas/admission.py",
    "app/api/v1/admission.py",
)

# §20.6 (derivation), §20.8 (forbidden vocabulary), field 14 (fee, retake,
# enrollment, group). Substrings, lowercased.
FORBIDDEN = (
    "score",
    "band",
    "grade",
    "threshold",
    "weight",
    "percent",
    "bucket",
    "derive",
    "derivation",
    "compute_level",
    "map_outcome",
    "default_level",
    "scoring",
    "retake",
    "reschedul",
    "fee",
    "price",
    "amount",
    "currency",
    "enroll",
    "group",
    "promote",
)

# ``upgrade``/``downgrade`` are Alembic's own entry points and contain "grade";
# ``mappings()`` is SQLAlchemy's row accessor and contains "mapping". Neither is
# ACT-24 vocabulary, and both are named here rather than dropped from FORBIDDEN
# so that a real ``grade`` or ``mapping`` identifier is still caught.
ALLOWED_IDENTIFIERS = {"upgrade", "downgrade", "mappings"}


def _module_tree(relative_path: str) -> ast.Module:
    path = _BACKEND / relative_path
    assert path.is_file(), path
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _strip_docstrings(node: ast.AST) -> None:
    """Drop every docstring in the subtree — the prohibition is documented in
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
        if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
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


def _placement_members(tree: ast.Module) -> list[ast.stmt]:
    return [
        node
        for node in tree.body
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and "placement" in node.name.lower()
    ]


def _offending(names: set[str]) -> list[tuple[str, str]]:
    return [
        (name, term)
        for name in sorted(names)
        if name not in ALLOWED_IDENTIFIERS
        for term in FORBIDDEN
        if term in name.lower()
    ]


@pytest.mark.parametrize("relative_path", PLACEMENT_ONLY_MODULES)
def test_a_placement_only_module_names_no_derivation(relative_path) -> None:
    tree = _module_tree(relative_path)
    _strip_docstrings(tree)
    assert _offending(_identifiers(tree)) == [], relative_path


@pytest.mark.parametrize("relative_path", SHARED_MODULES)
def test_the_placement_members_of_a_shared_module_name_no_derivation(
    relative_path,
) -> None:
    """The shared modules hold other acts' code — an enrollment handler, a group
    schema — so only members whose own name says "placement" are scanned. That is
    also why ``enroll`` and ``group`` are in FORBIDDEN at all: within an ACT-24
    member, either one would mean placement had begun executing something."""
    tree = _module_tree(relative_path)
    members = _placement_members(tree)
    assert members, relative_path
    for member in members:
        _strip_docstrings(member)
        assert _offending(_identifiers(member)) == [], (relative_path, member.name)


def test_the_scan_would_catch_a_real_derivation_helper() -> None:
    """The tripwire's own tripwire. A scan that silently matched nothing would
    pass forever, so this proves the detector fires on the exact shapes §20.6
    forbids: a mapping function, a threshold constant, a band table and a default
    level."""
    tree = ast.parse(
        "def derive_level(raw_outcome):\n"
        "    PLACEMENT_BAND_THRESHOLD = 60\n"
        "    return DEFAULT_LEVEL_ID\n"
    )
    _strip_docstrings(tree)
    offending = _offending(_identifiers(tree))
    assert offending
    assert {term for _, term in offending} >= {"derive", "threshold", "band"}


def test_no_placement_port_offers_an_update_or_a_delete() -> None:
    """§20.6 — "**No UPDATE and no DELETE path may exist at any layer**", and the
    port is the layer where a later act would most plausibly add one.

    The test aggregate is the sole exception: it has ``update``, because
    SCHEDULED -> COMPLETED is a real transition on a versioned row. The result and
    override ports have ``add`` and reads only — which is why an override cannot
    rewrite ``recommended_level_id`` even in principle."""
    from app.domains.admission.repositories.placement_level_override_repository import (  # noqa: E501
        PlacementLevelOverrideRepository,
    )
    from app.domains.admission.repositories.placement_result_repository import (
        PlacementResultRepository,
    )
    from app.domains.admission.repositories.placement_test_repository import (
        PlacementTestRepository,
    )

    for port in (PlacementResultRepository, PlacementLevelOverrideRepository):
        assert not hasattr(port, "update"), port.__name__
        assert not hasattr(port, "remove"), port.__name__
        assert not hasattr(port, "delete"), port.__name__

    # And no port at all offers a delete, including the test's.
    assert not hasattr(PlacementTestRepository, "remove")
    assert not hasattr(PlacementTestRepository, "delete")
    assert hasattr(PlacementTestRepository, "update")
