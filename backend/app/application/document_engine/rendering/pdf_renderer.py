"""ADR-045 T1/TQ10 — HTML/CSS → PDF rendering (WeasyPrint-class).

Linux/Docker runtime requires native libraries (pango, pangoft2,
harfbuzz, cairo, fontconfig, gdk-pixbuf). Windows development requires
the GTK/Pango runtime; PDF is validated in a Linux container when the
Windows runtime is absent (documented in the T1 completion report).

The renderer consumes the SAME safe HTML produced by the sandboxed
template renderer — no second, less-safe path exists.
"""

from __future__ import annotations

import base64


def render_html_to_pdf(*, html: str, base_url: str | None = None) -> bytes:
    try:
        import weasyprint
    except Exception as exc:  # missing GTK/Pango runtime
        raise RuntimeError(
            "WeasyPrint runtime unavailable (native libraries missing) — "
            "install the GTK/Pango runtime on Windows or run under "
            "Linux/Docker. Original error: "
        ) from exc
    return weasyprint.HTML(string=html, base_url=base_url).write_pdf()


def asset_ref_to_data_uri(path, mime: str = "image/png") -> str:
    """Embed a controlled asset as a data URI for self-contained PDFs
    (no network access at render time)."""
    return (
        f"data:{mime};base64,"
        + base64.b64encode(path.read_bytes()).decode("ascii")
    )
