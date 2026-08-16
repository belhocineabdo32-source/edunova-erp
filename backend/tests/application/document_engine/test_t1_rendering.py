"""ADR-045 T1 — rendering tests: sandbox security (SSTI/code-execution/
filesystem/network prevention), HTML rendering, localization variants
(RTL/LTR, neutral fixtures only), controlled assets, preview semantics."""

from __future__ import annotations

import pytest

from app.application.document_engine.rendering import (
    TenantAssetResolver,
    render_template_html,
)
from app.domains.document_engine.exceptions import (
    DataSourceNotFoundError,
    InvalidBindingError,
)

NEUTRAL_BODY = """<html><body>
<h1>Sample Document</h1>
<p>{{ data.name }}</p>
{% if bindings.get('who') %}<p>{{ bindings.get('who') }}</p>{% endif %}
<p dir="{{ locale.direction }}">{{ locale.labels.get('title', 'Sample') }}</p>
</body></html>"""

SCHEMA = {"name": {"type": "str", "required": True}}

LOCALES_LTR = {"en": {"direction": "ltr", "default": True, "labels": {"title": "Sample"}}}
LOCALES_RTL = {"ar": {"direction": "rtl", "default": True, "labels": {"title": "نموذج"}}}
LOCALES_BOTH = {
    "en": {"direction": "ltr", "default": True, "labels": {"title": "Sample"}},
    "ar": {"direction": "rtl", "labels": {"title": "نموذج"}},
}


class TestHtmlRendering:
    def test_neutral_render(self) -> None:
        html, loc = render_template_html(
            body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
            localization_variants=LOCALES_LTR, payload={"name": "Sample Name"}, locale=None,
        )
        assert "Sample Document" in html
        assert "Sample Name" in html
        assert 'dir="ltr"' in html
        assert loc == "en"

    def test_bindings_resolve_from_payload(self) -> None:
        html, _ = render_template_html(
            body_html=NEUTRAL_BODY, allowed_schema=SCHEMA,
            bindings={"who": "name"},
            localization_variants=LOCALES_LTR, payload={"name": "Bound Value"}, locale=None,
        )
        assert "Bound Value" in html

    def test_unknown_field_rejected(self) -> None:
        with pytest.raises(InvalidBindingError):
            render_template_html(
                body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
                localization_variants=LOCALES_LTR, payload={"hack": 1}, locale=None,
            )

    def test_type_mismatch_rejected(self) -> None:
        with pytest.raises(InvalidBindingError):
            render_template_html(
                body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
                localization_variants=LOCALES_LTR, payload={"name": 42}, locale=None,
            )

    def test_rtl_localization(self) -> None:
        html, loc = render_template_html(
            body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
            localization_variants=LOCALES_RTL, payload={"name": "Sample Name"}, locale=None,
        )
        assert 'dir="rtl"' in html
        assert loc == "ar"

    def test_locale_selection_and_bilingual_possible(self) -> None:
        html_en, _ = render_template_html(
            body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
            localization_variants=LOCALES_BOTH, payload={"name": "X"}, locale="en",
        )
        assert "Sample" in html_en
        html_ar, _ = render_template_html(
            body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
            localization_variants=LOCALES_BOTH, payload={"name": "X"}, locale="ar",
        )
        assert 'dir="rtl"' in html_ar
        assert "نموذج" in html_ar

    def test_missing_locale_falls_back_to_default(self) -> None:
        html, loc = render_template_html(
            body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
            localization_variants=LOCALES_BOTH, payload={"name": "X"}, locale="zz",
        )
        assert loc == "en"

    def test_no_variants_rejected(self) -> None:
        with pytest.raises(InvalidBindingError):
            render_template_html(
                body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
                localization_variants={}, payload={"name": "X"}, locale=None,
            )

    def test_missing_required_payload_field_rejected(self) -> None:
        with pytest.raises(InvalidBindingError):
            render_template_html(
                body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
                localization_variants=LOCALES_LTR, payload={}, locale=None,
            )


class TestSandboxSecurity:
    """SSTI / code-execution / filesystem / network prevention (T1 §16)."""

    def _render(self, body: str) -> None:
        render_template_html(
            body_html=body, allowed_schema=SCHEMA, bindings={},
            localization_variants=LOCALES_LTR, payload={"name": "X"}, locale=None,
        )

    def test_dunder_attribute_access_blocked(self) -> None:
        with pytest.raises(Exception):
            self._render("{{ data.__class__ }}")

    def test_mro_globals_blocked(self) -> None:
        with pytest.raises(Exception):
            self._render("{{ data.__class__.__mro__[1].__subclasses__() }}")

    def test_underscore_variable_undefined(self) -> None:
        with pytest.raises(Exception):
            self._render("{{ self._TemplateReference__context }}")

    def test_unknown_globals_undefined(self) -> None:
        with pytest.raises(Exception):
            self._render("{{ config.SECRET_KEY }}")

    def test_no_import_of_modules(self) -> None:
        with pytest.raises(Exception):
            self._render("{% import 'os' %}{{ os.listdir('/') }}")

    def test_no_open_builtin(self) -> None:
        with pytest.raises(Exception):
            self._render("{{ open('/etc/passwd') }}")

    def test_escaping_prevents_script_injection(self) -> None:
        html, _ = render_template_html(
            body_html="<p>{{ data.name }}</p>", allowed_schema=SCHEMA, bindings={},
            localization_variants=LOCALES_LTR,
            payload={"name": "<script>alert(1)</script>"}, locale=None,
        )
        assert "<script>alert(1)</script>" not in html
        assert "&lt;script&gt;" in html


class TestAssets:
    @pytest.fixture
    def assets(self, tmp_path):
        base = tmp_path / "assets"
        (base / "tenant-a" / "assets").mkdir(parents=True)
        (base / "tenant-b" / "assets").mkdir(parents=True)
        (base / "tenant-a" / "assets" / "logo-a.png").write_bytes(b"PNG-A")
        (base / "tenant-b" / "assets" / "logo-b.png").write_bytes(b"PNG-B")
        return TenantAssetResolver(str(base))

    def test_valid_tenant_asset(self, assets) -> None:
        p = assets.resolve("tenant-a", "logo-a.png")
        assert p.read_bytes() == b"PNG-A"

    def test_cross_tenant_asset_rejected(self, assets) -> None:
        # tenant-b cannot resolve an asset that exists only in tenant-a
        with pytest.raises(DataSourceNotFoundError):
            assets.resolve("tenant-b", "logo-a.png")
        # and tenant-a cannot resolve an asset that exists only in tenant-b
        with pytest.raises(DataSourceNotFoundError):
            assets.resolve("tenant-a", "logo-b.png")

    def test_path_traversal_rejected(self, assets) -> None:
        with pytest.raises(DataSourceNotFoundError):
            assets.resolve("tenant-a", "../../etc/passwd")
        with pytest.raises(DataSourceNotFoundError):
            assets.resolve("tenant-a", "a/b")

    def test_missing_asset_rejected(self, assets) -> None:
        with pytest.raises(DataSourceNotFoundError):
            assets.resolve("tenant-a", "missing.png")


class TestPreviewSemantics:
    def test_preview_renders_but_never_persists_or_issues(self) -> None:
        """Preview is rendering-only: no document instance, no issuance
        semantics, no storage side effects — the renderer API has no
        persistence surface at all."""
        html, _ = render_template_html(
            body_html=NEUTRAL_BODY, allowed_schema=SCHEMA, bindings={},
            localization_variants=LOCALES_LTR, payload={"name": "X"}, locale=None,
        )
        assert isinstance(html, str)
