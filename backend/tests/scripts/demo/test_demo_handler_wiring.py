"""The demo seed wires command handlers by hand — pin that wiring to the code.

``scripts/demo/*`` constructs the application handlers directly instead of
going through the API layer. Nothing type-checks those calls: a handler can
gain a constructor dependency and the seed keeps importing fine, failing only
when an operator runs it. That is exactly how the whole demo suite broke —
three finance handlers (contract, payment, refund) and two attendance
handlers had grown a dispatcher, and the seed was still calling the old
signature.

Walking the demo AST and comparing each ``*Handler(...)`` call with the
current class signature keeps that failure at test time. It needs no database
and no seed run, so it is cheap enough to run with the rest of the demo facts.

The top-level ``scripts/*`` smoke commands wire the same handlers and drift
the same way, so they are covered by the same walk.
"""

from __future__ import annotations

import ast
import importlib
import inspect
import pkgutil
from pathlib import Path

import app.application as application_package
import scripts.demo

BACKEND_ROOT = Path(__file__).resolve().parents[3]
DEMO_PACKAGE = Path(scripts.demo.__file__).parent


def _handler_signatures() -> dict[str, inspect.Signature]:
    """Every ``*Handler`` class in ``app.application``, by class name."""
    found: dict[str, inspect.Signature] = {}
    for info in pkgutil.walk_packages(
        application_package.__path__, application_package.__name__ + "."
    ):
        try:
            module = importlib.import_module(info.name)
        except Exception:  # pragma: no cover - import-time optional deps
            continue
        for name, obj in vars(module).items():
            if (
                name.endswith("Handler")
                and inspect.isclass(obj)
                and obj.__module__ == module.__name__
            ):
                try:
                    found.setdefault(name, inspect.signature(obj))
                except (TypeError, ValueError):  # pragma: no cover
                    pass
    return found


def _stale_calls(path: Path, handlers: dict[str, inspect.Signature]) -> list[str]:
    problems: list[str] = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    except SyntaxError as exc:  # pragma: no cover - a broken script is its own test
        return [f"{path.relative_to(BACKEND_ROOT).as_posix()} does not parse: {exc}"]
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        name = node.func.id
        if name not in handlers:
            continue
        params = list(handlers[name].parameters.values())
        positional = [
            p
            for p in params
            if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
        ]
        keywords = {kw.arg for kw in node.keywords if kw.arg}
        covered = {p.name for p in positional[: len(node.args)]} | keywords

        where = f"{path.relative_to(BACKEND_ROOT).as_posix()}:{node.lineno} {name}"
        missing = [
            p.name for p in positional if p.default is p.empty and p.name not in covered
        ]
        if missing:
            problems.append(f"{where} is missing {', '.join(missing)}")
        if len(node.args) > len(positional) and not any(
            p.kind is p.VAR_POSITIONAL for p in params
        ):
            problems.append(
                f"{where} passes {len(node.args)} positional arguments, "
                f"the handler accepts {len(positional)}"
            )
        unknown = keywords - {p.name for p in params}
        if unknown:
            problems.append(f"{where} passes unknown keyword(s) {', '.join(sorted(unknown))}")
    return problems


def test_every_demo_handler_call_matches_the_current_signature() -> None:
    handlers = _handler_signatures()
    assert handlers, "no handler classes were discovered in app.application"

    problems: list[str] = []
    for path in sorted(DEMO_PACKAGE.glob("*.py")):
        problems.extend(_stale_calls(path, handlers))

    assert not problems, "stale demo seed wiring:\n  " + "\n  ".join(problems)


def test_every_script_handler_call_matches_the_current_signature() -> None:
    handlers = _handler_signatures()
    assert handlers, "no handler classes were discovered in app.application"

    problems: list[str] = []
    for path in sorted((BACKEND_ROOT / "scripts").glob("*.py")):
        problems.extend(_stale_calls(path, handlers))

    assert not problems, "stale smoke-script wiring:\n  " + "\n  ".join(problems)
