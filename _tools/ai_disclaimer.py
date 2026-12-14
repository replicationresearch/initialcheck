"""Shared "AI-generated output" disclaimer banner for every R2 initial-check page.

Used by build_site.py (overview page, submission pages, and every copied
report under _site/<sid>/), build_outcomes.py (OUTCOMES.html) and
annotate_manuscript.py (ANNOTATED_manuscript.html). The banner carries inline
styles so it renders consistently inside third-party report HTML as well.
"""
from __future__ import annotations

import re

MARKER = "data-r2-ai-disclaimer"

TITLE = "AI-generated assessment: not a final verdict"
TEXT = (
    "This is AI-generated output based on R2's standardized initial-check procedure. "
    "It is not the final verdict on a submission; it provides an additional basis for "
    "judgments on easy-to-check criteria (e.g., whether an ethics statement exists). "
    "The editorial team does not adopt any of it without having read the entire article "
    "independently of this assessment."
)


def disclaimer_html() -> str:
    """Return the banner as a self-styled HTML block."""
    return (
        f'<div class="r2-ai-disclaimer" role="note" {MARKER}="1" '
        'style="box-sizing:border-box;margin:12px auto;max-width:1100px;padding:10px 16px;'
        'background:#fff7e6;border:1px solid #f0c36d;border-left:6px solid #d98e04;border-radius:4px;'
        'color:#3d2c00;font:14px/1.45 -apple-system,Segoe UI,Calibri,Carlito,Arial,sans-serif;">'
        f'<strong style="display:block;margin-bottom:2px;">&#9888; {TITLE}</strong>'
        f"{TEXT}</div>"
    )


def inject(html_bytes: bytes) -> bytes:
    """Insert the banner right after <body ...> unless it is already present."""
    if MARKER.encode("utf-8") in html_bytes:
        return html_bytes
    m = re.search(rb"<body\b[^>]*>", html_bytes, re.IGNORECASE)
    if not m:
        return html_bytes
    block = ("\n" + disclaimer_html() + "\n").encode("utf-8")
    return html_bytes[: m.end()] + block + html_bytes[m.end():]
