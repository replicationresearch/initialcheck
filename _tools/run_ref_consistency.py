"""Run the official ScienceVerse metacheck (pytacheck) reference-consistency
check on a GROBID manuscript and write a clean house-style HTML report.

This is the "switch to the official engine" half of the fix for
replicationresearch/initialcheck#1.  The AI-generated "ChetaMeck" engine listed
naive "word (year)" strings (``File (2020)``, ``Was (1401)`` ...) as in-text
citations.  The official Python port reads real GROBID ``<ref>`` nodes and does
not do that, so it produces far fewer false orphans.

The report it writes is additionally passed through the naive-citation filter
(``filter_ref_consistency``) so that no "word (year)" false positive can leak
through, whatever engine produced the data.

Usage (run with a Python that has the ``metacheck`` package installed, e.g. the
metacheck venv):
    python run_ref_consistency.py <manuscript.xml> <outdir>

Writes, next to the manuscript:
    * metacheck_ref_consistency.html  - a clean, self-contained HTML report
    * ref_consistency.json            - the machine-readable table
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

try:
    from filter_ref_consistency import _classify, COMMON_WORDS, filter_summary
except ImportError:  # pragma: no cover - when run as a script from another cwd
    from _tools.filter_ref_consistency import _classify, COMMON_WORDS, filter_summary


_CSS = """
:root{--accent:#009dd0;--accent-dark:#00769c;--accent-soft:#e6f5fa;--ink:#1c2733;
--ink-soft:#4a5866;--muted:#75828f;--rule:#cfe8f2;--bg:#ffffff;--bg-alt:#f6f8fa;
--sans:"Carlito","Calibri","Segoe UI",Arial,sans-serif;}
*{box-sizing:border-box}
body{font-family:var(--sans);max-width:960px;margin:0 auto;padding:0 1rem 3rem;
color:var(--ink);line-height:1.55;background:var(--bg);font-size:16px}
h2{font-family:var(--sans);font-size:1.25rem;color:var(--ink);
border-bottom:2px solid var(--accent);padding-bottom:.35rem;margin:2rem 0 .8rem}
h3{color:var(--ink);font-size:1.05rem;margin:1.2rem 0 .5rem}
p{margin:.6rem 0}
table{border-collapse:collapse;width:100%;margin:1rem 0}
th,td{border:1px solid var(--rule);padding:.5rem .7rem;text-align:left;
vertical-align:top;font-size:.95rem}
th{background:var(--accent-soft);color:var(--accent-dark);font-weight:700;
border-bottom:2px solid var(--accent)}
tr:nth-child(even) td{background:var(--bg-alt)}
.badge{display:inline-block;padding:.15rem .5rem;border-radius:4px;
background:var(--accent-soft);color:var(--accent-dark);font-weight:700;
border:1px solid var(--rule)}
.badge.red{background:#fdecea;color:#b02a1f;border-color:#f2c3bf}
.badge.yellow{background:#fff4dd;color:#9a6b00;border-color:#f2dca4}
.badge.green{background:#e2f3e4;color:#1c7a34;border-color:#bfe3c4}
.note{color:var(--muted);font-size:.9rem}
"""


def _is_na(v):
    """True when ``v`` is a missing value (None, pandas NA, the string '<NA>')."""
    if v is None:
        return True
    if isinstance(v, str):
        return v.strip() == "" or v.strip().lower() == "<na>"
    try:
        import pandas as pd
        return bool(pd.isna(v))
    except Exception:
        return False


def _rows(res):
    """Yield (bib_id, reference, contents, text) tuples from the result table."""
    tab = res["table"]
    for _, r in tab.iterrows():
        yield (r.get("bib_id"), r.get("reference"), r.get("contents"), r.get("text"))


def _report(res, title):
    """Build a self-contained HTML report from the official result table."""
    rows = list(_rows(res))
    uncited, orphans = [], []
    for bib_id, reference, contents, text in rows:
        if not _is_na(bib_id) and _is_na(contents):
            uncited.append(reference)
        elif _is_na(bib_id) and not _is_na(contents):
            orphans.append((contents, text))

    # Build the surname whitelist from ALL reference values in the table (not
    # just the uncited ones), so real surnames are recognised and the post
    # filter never drops a genuine orphan from the official engine.
    surnames = set()
    for bib_id, reference, contents, text in rows:
        if isinstance(reference, str):
            for m in re.finditer(r"([A-Z][A-Za-zÀ-ÿ'’\-]+),\s", reference):
                name = m.group(1)
                if name.lower() not in COMMON_WORDS:
                    surnames.add(name)

    # Filter naive "word (year)" false-positive orphans.
    kept_orphans = []
    dropped = []
    for contents, text in orphans:
        if _classify(str(contents), surnames) == "drop":
            dropped.append(str(contents).strip())
        else:
            kept_orphans.append((contents, text))

    n_uncited = len(uncited)
    n_orphans = len(kept_orphans)
    if n_uncited or n_orphans:
        badge, badge_cls = "Issue", "red"
    elif dropped or not rows:
        badge, badge_cls = "Review needed", "yellow"
    else:
        badge, badge_cls = "No issues", "green"
    summary = (f"{n_uncited} reference(s) not cited, {n_orphans} orphan citation(s), "
               f"{len(dropped)} suppressed by the heuristic.")
    if not rows:
        summary = "No reference data extracted."
    metadata = {"summary_text": summary, "traffic_light": badge_cls,
                "filter": filter_summary(dropped, kept_orphans)}

    def esc(v):
        return html.escape(str(v)) if v is not None else ""

    parts = []
    parts.append('<!doctype html><html lang="en"><head><meta charset="utf-8">')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append(f"<title>{esc(title)}</title><style>{_CSS}</style></head><body>")
    parts.append(f"<h2>{esc(title)}</h2>")
    parts.append(f'<p><span class="badge {badge_cls}">{esc(badge)}</span> '
                 f'<span class="note">{summary}</span></p>')

    if uncited:
        parts.append("<h3>References in the list that are not cited in the text</h3>")
        parts.append("<table><thead><tr><th>Reference in reference list</th></tr></thead><tbody>")
        for ref in uncited:
            parts.append(f"<tr><td>{esc(ref)}</td></tr>")
        parts.append("</tbody></table>")

    if kept_orphans:
        parts.append("<h3>In-text citations without a matching reference</h3>")
        parts.append("<table><thead><tr><th>In-text citation(s)</th><th>Context</th></tr></thead><tbody>")
        for contents, text in kept_orphans:
            parts.append(f"<tr><td>{esc(contents)}</td><td>{esc(text)}</td></tr>")
        parts.append("</tbody></table>")

    if dropped:
        parts.append("<h3>Suppressed citations for review</h3>")
        parts.append("<p class=\"note\">The following naive 'word (year)' strings were "
                     "flagged by a heuristic and may include genuine citations:</p>")
        parts.append("<ul>" + "".join(f"<li>{esc(d)}</li>" for d in dropped) + "</ul>")

    if badge_cls == "green":
        parts.append("<p class=\"note\">Every reference is cited and every citation has "
                     "a matching reference.</p>")

    parts.append("</body></html>")
    return "\n".join(parts), metadata


def render(res, title="Reference consistency (official metacheck)"):
    return _report(res, title)[0]


def run(manuscript_xml, outdir):
    """Run the official metacheck ref_consistency and write the report files.

    Returns a dict with the written paths and the result metadata.
    """
    import metacheck
    from metacheck.modules.ref_consistency import ref_consistency

    manuscript_xml = Path(manuscript_xml)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    paper = metacheck.read(manuscript_xml)
    res = ref_consistency(paper)

    report_html, metadata = _report(res, "Reference consistency (official metacheck)")
    html_path = outdir / "metacheck_ref_consistency.html"
    html_path.write_text(report_html, encoding="utf-8")

    # Machine-readable table (convert NA to None for clean JSON).
    import pandas as pd
    tab = res["table"].copy()
    tab = tab.where(pd.notna(tab), None)
    json_path = outdir / "ref_consistency.json"
    json_path.write_text(
        json.dumps({
            "engine": "metacheck (official python port)",
            "manuscript": str(manuscript_xml),
            **metadata,
            "raw": {"traffic_light": res.get("traffic_light"),
                    "summary_text": res.get("summary_text"),
                    "summary_table": res["summary_table"].to_dict(orient="records")},
            "table": tab.to_dict(orient="records"),
        }, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    return {
        "html": str(html_path),
        "json": str(json_path),
        "traffic_light": metadata["traffic_light"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Run the official metacheck reference-consistency check on a "
                    "GROBID manuscript and write a clean HTML report.")
    ap.add_argument("manuscript_xml", type=Path)
    ap.add_argument("outdir", type=Path)
    args = ap.parse_args(argv)

    if not args.manuscript_xml.exists():
        print(f"ERROR: manuscript not found: {args.manuscript_xml}", file=sys.stderr)
        return 2
    try:
        out = run(args.manuscript_xml, args.outdir)
    except ImportError as e:
        print("ERROR: the official `metacheck` (pytacheck) package is not "
              f"installed in this environment: {e}", file=sys.stderr)
        print("  Install it (Python >= 3.11) and re-run, or fall back to the "
              "filtered ChetaMeck report.", file=sys.stderr)
        return 2
    print(f"Wrote {out['html']}")
    print(f"Wrote {out['json']}")
    print(f"traffic_light: {out['traffic_light']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
