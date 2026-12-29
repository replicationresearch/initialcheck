"""Shared "AI-generated output" disclaimer banner for every R2 initial-check page.

Used by build_site.py (overview page, submission pages, and every copied
report under _site/<sid>/), build_outcomes.py (OUTCOMES.html) and
annotate_manuscript.py (ANNOTATED_manuscript.html). The banner carries inline
styles so it renders consistently inside third-party report HTML as well.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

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


# ---------------------------------------------------------------------------
# Retrospective checks: run after the desk stage with the current pipeline/model setup.
# findings.json may carry
#   "retrospective": {"check_date": "2026-12-15", "model": "Claude Opus 5.5",
#                     "submitted": "2025-11-15", "stage": "Under review (1st round)",
#                     "checked_version": "bioRxiv v1 (https://doi.org/...)"}
# ---------------------------------------------------------------------------
RETRO_MARKER = "data-r2-retrospective"
RETRO_TITLE = "Retrospective check: not part of the desk assessment"
COMPARISON_TITLE = "Added for comparison: not part of the assessment"


def retrospective_info(findings: dict) -> dict:
    r = findings.get("retrospective") if isinstance(findings, dict) else None
    if r is True:
        return {"_": True}
    return r if isinstance(r, dict) and r else {}


def retrospective_info_from_dir(path) -> dict:
    try:
        return retrospective_info(json.loads((Path(path) / "findings.json").read_text(encoding="utf-8-sig")))
    except Exception:
        return {}


def retrospective_html(info: dict) -> str:
    """Banner for a check that was run after the desk stage (empty string otherwise)."""
    if not info:
        return ""
    e = lambda k: html.escape(str(info.get(k, "")).strip())
    when = f" on {e('check_date')}" if info.get("check_date") else ""
    model = f" ({e('model')})" if info.get("model") else ""
    ctx = []
    if info.get("submitted"):
        ctx.append(f"submitted {e('submitted')}")
    if info.get("stage"):
        ctx.append(f"stage when checked: {e('stage')}")
    ctx_txt = f" ({'; '.join(ctx)})" if ctx else ""
    ver = f" Version checked: {e('checked_version')}." if info.get("checked_version") else ""
    text = (
        f"This check was run retrospectively{when} with the current pipeline and model setup{model}, following the "
        f"current standardized procedure, after the submission had already passed the desk stage{ctx_txt}. "
        "It was not carried out at the desk assessment, was not sent to the authors at that stage, and did "
        f"not inform the editorial decisions taken so far.{ver}"
    )
    return _note_html(RETRO_TITLE, text)


def comparison_html(text: str) -> str:
    """Banner for a report that was added to compare tools, in place of the one above."""
    return _note_html(COMPARISON_TITLE, html.escape(text))


def _note_html(title: str, text: str) -> str:
    return (
        f'<div class="r2-retrospective" role="note" {RETRO_MARKER}="1" '
        'style="box-sizing:border-box;margin:12px auto;max-width:1100px;padding:10px 16px;'
        'background:#eef4fb;border:1px solid #9cc0e6;border-left:6px solid #2f6fb3;border-radius:4px;'
        'color:#102a43;font:14px/1.45 -apple-system,Segoe UI,Calibri,Carlito,Arial,sans-serif;">'
        f'<strong style="display:block;margin-bottom:2px;">&#8634; {title}</strong>'
        f"{text}</div>"
    )


def inject_retrospective(html_bytes: bytes, info: dict, comparison: str = "") -> bytes:
    """Insert the retrospective (or comparison) banner after the AI disclaimer (or after <body>)."""
    if not (info or comparison) or RETRO_MARKER.encode("utf-8") in html_bytes:
        return html_bytes
    banner = comparison_html(comparison) if comparison else retrospective_html(info)
    block = ("\n" + banner + "\n").encode("utf-8")
    m = re.search(rb'<div class="r2-ai-disclaimer"[^>]*>.*?</div>', html_bytes, re.DOTALL)
    if not m:
        m = re.search(rb"<body\b[^>]*>", html_bytes, re.IGNORECASE)
    if not m:
        return html_bytes
    return html_bytes[: m.end()] + block + html_bytes[m.end():]