"""Remove naive "word (year)" false-positive orphan citations from a report.

The bug (replicationresearch/initialcheck#1) is that a reference-consistency
report lists in-text "citations" that are not real citations. They are
produced by naive pattern matching of "a word followed by a year", e.g.
``File (2020)``, ``Was (1401)``, ``The (2002)``, ``Ag (697)``.

This script re-reads a ChetaMeck / metacheck report (HTML) and removes those
rows from the ``ref_consistency`` module, then rewrites the module's summary
counts so only real references are shown.

A row is treated as a false positive (removed) only when it is an "orphan
citation" row (the reference column says "No matching reference") **and** its
in-text citation matches the naive single-token + parenthesised-number shape
**and** that token is not a real author surname found in the report's own
reference list.  Genuine multi-author citations ("Smith et al., 2010"),
two-author citations ("Smith & Jones, 2010") and single-author citations to a
real surname ("Theeke (2009)") are never touched.

Usage (run with the metacheck .venv Python):
    python filter_ref_consistency.py <report.html> [<report.html> ...]
        [--inplace] [--out-dir DIR] [--write-json]

By default the cleaned report is written next to the input with a
``.filtered.html`` suffix and the input is left untouched.  With ``--inplace``
the file is overwritten.  A small JSON summary of what was removed is written
to ``<report>.filtered.json`` (or ``--write-json PATH``).
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

# The orphan-citation row shape emitted by the report: the reference column is
# exactly the "No matching reference" marker and the second cell holds the
# in-text citation.
ORPHAN_ROW = re.compile(
    r'<tr><td class="cell-r">No matching reference</td><td>(.*?)</td></tr>',
    re.DOTALL,
)

# The naive shape: a single word (with optional apostrophe / hyphen) followed
# by a parenthesised number, e.g. "File (2020)".
NAIVE = re.compile(r"^([A-Za-z][A-Za-z'’.\-]*)\s*\(\s*(\d{1,4})\s*\)$")

# A plausible publication year.
CURRENT_YEAR = 2026
YEAR_MIN = 1900


def _human_surnames(report_html):
    """Return the set of human author surnames in the report's reference list.

    Human surnames are the capitalized tokens that are immediately followed by
    a comma in the author position ("Surname, Initials").  Organisation authors
    ("World Health Organization.", "Office of the Surgeon General.") are not
    followed by a comma, so their words are not treated as surnames.  This is
    what lets us keep a real citation like "Theeke (2009)" while dropping the
    fragment "Organization (2025)".
    """
    surnames = set()
    for m in re.finditer(r"([A-Z][A-Za-zÀ-ÿ'’\-]+),\s", report_html):
        surnames.add(m.group(1))
    return surnames


def _base_token(token):
    """Strip a trailing possessive/plural 's from a candidate surname."""
    return token.rstrip("'’sS").rstrip("'’")


def _classify(citation_text, surnames):
    """Return 'drop' / 'keep' for one orphan-citation cell.

    'drop' means the citation is a naive "word (year)" false positive.
    """
    citation = html.unescape(citation_text).strip()
    m = NAIVE.match(citation)
    if not m:
        # Not the naive single-token + year shape (e.g. "et al.", "&", a full
        # reference) - never a naive false positive.
        return "keep"
    token, year = m.group(1), m.group(2)
    year_ok = YEAR_MIN <= int(year) <= CURRENT_YEAR
    if not year_ok:
        # e.g. "Was (1401)", "Ag (697)" - not a plausible year.
        return "drop"
    base = _base_token(token)
    if base in surnames:
        # A real author surname -> a genuine citation, keep it.
        return "keep"
    # A single isolated word that is not a real author surname -> fragment of
    # a longer citation produced by the naive matcher.
    return "drop"


def filter_report(report_html):
    """Remove naive false-positive orphan citations from a report.

    Returns ``(new_html, removed, kept)`` where ``removed``/``kept`` are the
    lists of citation strings that were removed / left in place.
    """
    surnames = _human_surnames(report_html)
    removed, kept = [], []

    def replace(m):
        citation_text = m.group(1)
        verdict = _classify(citation_text, surnames)
        if verdict == "drop":
            removed.append(html.unescape(citation_text).strip())
            return ""
        kept.append(html.unescape(citation_text).strip())
        return m.group(0)

    new_html = ORPHAN_ROW.sub(replace, report_html)

    # Rewrite the orphan-citation counts in both the module summary and the
    # top-level summary list (e.g. "... 18 orphan citations" -> "... N ...").
    remaining = len(kept)
    new_html = re.sub(
        r"(\d+)\s+orphan\s+citations?",
        lambda m: f"{remaining} orphan citation" if remaining == 1
        else f"{remaining} orphan citations",
        new_html,
    )
    return new_html, removed, kept


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Remove naive 'word (year)' false-positive orphan citations "
                    "from a reference-consistency report.")
    ap.add_argument("reports", nargs="+", type=Path,
                    help="report HTML file(s) to clean")
    ap.add_argument("--inplace", action="store_true",
                    help="overwrite the input file instead of writing a .filtered.html")
    ap.add_argument("--out-dir", type=Path, default=None,
                    help="write cleaned reports into this directory")
    ap.add_argument("--write-json", default=None,
                    help="write a JSON summary to this path")
    args = ap.parse_args(argv)

    summaries = []
    for report in args.reports:
        if not report.exists():
            print(f"skip {report}: not found", file=sys.stderr)
            continue
        orig = report.read_text(encoding="utf-8")
        new_html, removed, kept = filter_report(orig)
        if args.out_dir:
            out = args.out_dir / report.name
        elif args.inplace:
            out = report
        else:
            out = report.with_name(report.stem + ".filtered.html")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(new_html, encoding="utf-8")
        summaries.append({
            "report": str(report),
            "output": str(out),
            "removed": removed,
            "kept": kept,
        })
        print(f"{report}: removed {len(removed)} naive false-positive orphan "
              f"citations, kept {len(kept)}.  Wrote {out}")

    if args.write_json:
        out = Path(args.write_json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summaries, indent=2, ensure_ascii=False),
                       encoding="utf-8")
        print(f"Wrote summary {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
