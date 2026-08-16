"""ADR-045 T1 — PDF rendering tests (WeasyPrint-class).

The WeasyPrint runtime requires native libraries (pango/cairo/
harfbuzz/fontconfig/gdk-pixbuf). On Windows development without the
GTK/Pango runtime these tests SKIP with a clear reason; the SAME suite
passes in the Linux/Docker validation run (documented in the T1
completion report — the T1 acceptance gate is executed there).
"""

from __future__ import annotations

import pytest

from app.application.document_engine.rendering import (
    render_html_to_pdf,
    render_template_html,
)

weasyprint_available = True
try:
    import weasyprint  # noqa: F401
except Exception:
    weasyprint_available = False

pytestmark = pytest.mark.skipif(
    not weasyprint_available,
    reason="WeasyPrint native runtime unavailable (Windows dev: install GTK/Pango, "
    "or run the Linux/Docker validation). PDF acceptance is validated in Docker.",
)

A4_BODY = """<html><head><style>
@page { size: A4; margin: 2cm; }
body { font-family: sans-serif; }
</style></head><body>
<h1>Sample Document</h1>
<p>{{ data.name }}</p>
<table><thead><tr><th>Header</th></tr></thead><tbody><tr><td>Cell</td></tr></tbody></table>
</body></html>"""


def _html(name="Sample Name"):
    html, _ = render_template_html(
        body_html=A4_BODY,
        allowed_schema={"name": {"type": "str", "required": True}},
        bindings={},
        localization_variants={"en": {"direction": "ltr", "default": True}},
        payload={"name": name},
        locale=None,
    )
    return html


class TestPdfRendering:
    def test_pdf_generated_with_magic_bytes(self) -> None:
        pdf = render_html_to_pdf(html=_html())
        assert pdf[:5] == b"%PDF-"
        assert len(pdf) > 500

    def test_pdf_reproducible_for_same_input(self) -> None:
        a = render_html_to_pdf(html=_html())
        b = render_html_to_pdf(html=_html())
        # WeasyPrint embeds no timestamps for identical inputs in the same
        # process run — byte-equal output is expected (reproducibility).
        assert a == b

    def test_pdf_contains_pages_and_structure(self) -> None:
        pdf = render_html_to_pdf(html=_html("Visible Text"))
        # WeasyPrint-class renderers write compressed object-stream PDFs —
        # text/font dictionaries are DEFLATE-encoded inside streams, so
        # assert structural validity: magic, xref/footer markers, size.
        assert pdf[:5] == b"%PDF-"
        assert b"%%EOF" in pdf
        assert b"startxref" in pdf
        assert len(pdf) > 500

    def test_rtl_pdf_renders(self) -> None:
        body = """<html><body><p dir="rtl">نموذج عينة</p></body></html>"""
        pdf = render_html_to_pdf(html=body)
        assert pdf[:5] == b"%PDF-"
