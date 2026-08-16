"""ADR-045 T1 — safe template rendering (TQ10 / security model §16).

The renderer uses a Jinja2 **SandboxedEnvironment** with:
  * HTML autoescaping (XSS/SSTI defense);
  * StrictUndefined (unknown variables raise, never silently render);
  * NO extensions, NO `include`/`import` of arbitrary templates, NO
    custom globals, NO filesystem loader (template source comes only
    from the stored definition string).

Templates receive ONLY: `data` (the validated typed payload — plain
dicts/lists/scalars), `bindings` (pre-computed typed field bindings),
and `locale` (direction/labels of the requested localization variant).
There is no `config`, no ORM/session, no app object, no filesystem, no
network primitive in the context. Attribute access on underscored
attributes is denied by the sandbox ({{ data.__class__ }} raises).
"""

from __future__ import annotations

from typing import Any

from jinja2 import (
    StrictUndefined,
    select_autoescape,
)
from jinja2.sandbox import SandboxedEnvironment

from app.domains.document_engine.exceptions import InvalidBindingError
from app.domains.document_engine.typing.binding import validate_payload

_environment = SandboxedEnvironment(
    autoescape=select_autoescape(enabled_extensions=("html", "htm", "xml")),
    undefined=StrictUndefined,
    extensions=(),
    enable_async=False,
    keep_trailing_newline=True,
)


def render_template_html(
    *,
    body_html: str,
    allowed_schema: dict[str, Any],
    bindings: dict[str, str],
    localization_variants: dict[str, Any],
    payload: dict[str, Any] | None,
    locale: str | None,
) -> tuple[str, str]:
    """Render a stored template definition to HTML.

    Returns (rendered_html, effective_locale). The payload is validated
    against the declared allowed schema BEFORE rendering (typed binding
    foundation); binding paths are re-resolved from the validated payload.
    Raises InvalidBindingError for any schema/binding violation.
    """
    variants = localization_variants or {}
    effective_locale, variant = _resolve_locale(variants, locale)
    validated = validate_payload(payload or {}, allowed_schema)
    bound: dict[str, Any] = {}
    for name, path in bindings.items():
        value: Any = validated
        for segment in path.split("."):
            if not isinstance(value, dict) or segment not in value:
                raise InvalidBindingError(
                    f"Binding '{name}' path '{path}' could not be resolved "
                    "from the validated payload"
                )
            value = value[segment]
        bound[name] = value
    template = _environment.from_string(body_html)
    rendered = template.render(
        data=validated,
        bindings=bound,
        locale={
            "code": effective_locale,
            "direction": variant.get("direction", "ltr"),
            "labels": variant.get("labels", {}),
        },
    )
    return rendered, effective_locale


def _resolve_locale(
    variants: dict[str, Any], requested: str | None,
) -> tuple[str, dict[str, Any]]:
    if not variants:
        raise InvalidBindingError(
            "Template has no localization variants defined"
        )
    if requested is not None and requested in variants:
        return requested, variants[requested]
    for code, variant in variants.items():
        if variant.get("default"):
            return code, variant
    # deterministic fallback: first sorted locale (no language hard-coding)
    first = sorted(variants)[0]
    return first, variants[first]


def validate_template_compiles(body_html: str) -> None:
    """Compile-only validation (used at publish/preview paths)."""
    try:
        _environment.parse(body_html)
    except Exception as exc:  # Jinja2 TemplateSyntaxError etc.
        raise InvalidBindingError(f"Template body does not compile: {exc}") from exc
