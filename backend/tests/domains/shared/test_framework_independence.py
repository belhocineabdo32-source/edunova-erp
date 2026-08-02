from __future__ import annotations

from pathlib import Path

import pytest

DOMAIN_ROOT = Path(__file__).resolve().parents[3] / "app" / "domains"

FORBIDDEN_IMPORTS = (
    "fastapi",
    "starlette",
    "jose",
    "sqlalchemy",
    "flask",
    "contextvars",
    "django",
)


def _domain_source_files() -> list[Path]:
    return sorted(DOMAIN_ROOT.rglob("*.py"))


@pytest.mark.parametrize("module_name", [str(p) for p in _domain_source_files()])
def test_domain_module_has_no_framework_imports(module_name: str) -> None:
    path = Path(module_name)
    source = path.read_text(encoding="utf-8")
    stripped = "\n".join(
        line
        for line in source.splitlines()
        if not line.strip().startswith("#") and not line.strip().startswith('"""')
    )
    for framework in FORBIDDEN_IMPORTS:
        assert framework not in stripped, (
            f"{path.relative_to(DOMAIN_ROOT)} imports forbidden framework "
            f"module '{framework}'"
        )
