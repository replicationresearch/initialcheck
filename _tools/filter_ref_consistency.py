"""Remove naive "word (year)" false-positive orphan citations from a report.

The bug (replicationresearch/initialcheck#1) is that a reference-consistency
report lists in-text "citations" that are not real citations. They are
produced by naive pattern matching of "a word followed by a year", e.g.
``File (2020)``, ``Was (1401)``, ``The (2002)``, ``Ag (697)``.

This script re-reads a ChetaMeck / metacheck report (HTML) and removes those
rows from the ``ref_consistency`` module, then updates the orphan-citation
count in the free-text summary. Review the suppressed rows for genuine names.

A row is treated as a false positive (removed) only when it is an "orphan
citation" row (the reference column says "No matching reference") **and** its
in-text citation matches the naive single-token + parenthesised-number shape
**and** either the year is implausible or the single word is a common non-name
word / month.  Genuine multi-author citations ("Smith et al., 2010"),
two-author citations ("Smith & Jones, 2010"), single-author citations to a
real surname ("Theeke (2009)") and a single word that is not a common word
(a possible genuine missing reference, e.g. "Galluci (2019)") are never
dropped.  This is a heuristic: it cannot perfectly separate a naive false
positive from a genuine missing reference without the source text or the
engine's citation context.

Usage (run with the metacheck .venv Python):
    python filter_ref_consistency.py <report.html> [<report.html> ...]
        [--inplace] [--out-dir DIR] [--write-json]

By default the cleaned report is written next to the input with a
``.filtered.html`` suffix and the input is left untouched.  With ``--inplace``
the file is overwritten.  A small JSON summary of what was removed is written
when ``--write-json PATH`` is specified.
"""
import argparse
import datetime
import html
import json
import re
import sys
from pathlib import Path

# The orphan-citation row shape emitted by the report: the reference column is
# exactly the "No matching reference" marker and the second cell holds the
# in-text citation.
ORPHAN_ROW = re.compile(
    r'<tr>\s*<td\s+class="cell-r">\s*No matching reference\s*</td>\s*'
    r'<td>((?:(?!</td>).)*)</td>\s*</tr>',
    re.DOTALL | re.IGNORECASE,
)

ORPHAN_COUNT = re.compile(r"(\d+)\s+orphan\s+citations?\b", re.I)


def update_count(text, count):
    return ORPHAN_COUNT.sub(f"{count} orphan citation" + ("" if count == 1 else "s"), text)


def filter_summary(removed, kept):
    return {"raw_orphans": len(removed) + len(kept), "orphan_count": len(kept),
            "suppressed": removed, "rule": "single-token common word or year outside "
            f"{YEAR_MIN}–{CURRENT_YEAR}"}


# The naive shape: a single word (with optional apostrophe / hyphen) followed
# by a parenthesised number, e.g. "File (2020)".
NAIVE = re.compile(r"^([A-Za-z][A-Za-z'’.\-]*)\s*\(\s*(\d{1,4})\s*\)$")

# A plausible publication year.  Allow one year past the current date so
# forthcoming works are not mistaken for false positives.
CURRENT_YEAR = datetime.date.today().year + 1
YEAR_MIN = 1900

# Common English words and month names that appear before a year in prose but
# are not human surnames.  A naive "word (year)" fragment whose token is one of
# these is a false positive.  This lets us drop e.g. "File (2020)", "The (2002)"
# and "November (2025)" while keeping a genuine orphan citation whose author is
# cited but simply missing from the reference list (e.g. "Galluci (2019)").
# NOTE: this is a heuristic; it cannot perfectly separate a naive false positive
# from a genuine missing reference without the source text / citation context.
COMMON_WORDS = {
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december",
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "at", "for", "with",
    "by", "from", "as", "is", "was", "were", "be", "been", "being", "are", "am",
    "have", "has", "had", "do", "does", "did", "will", "would", "can", "could",
    "may", "might", "should", "this", "that", "these", "those", "it", "its",
    "he", "she", "they", "we", "you", "our", "your", "their", "him", "her",
    "us", "me", "my", "file",
    "files", "data", "dataset", "figure", "fig", "table", "study", "studies",
    "however", "although", "therefore", "thus", "whereas", "while", "because",
    "since", "so", "but", "yet", "also", "then", "now", "when", "where",
    "which", "who", "whom", "what", "there", "here", "not", "no", "yes", "one",
    "two", "three", "all", "some", "any", "each", "every", "more", "most",
    "other", "another", "such", "same", "very", "just", "only", "even", "well",
    "much", "many", "few", "several", "via", "using", "used", "use", "based",
    "according", "per", "between", "among", "within", "through", "during",
    "after", "before", "above", "below", "under", "over", "about", "number",
    "numbers", "percentage", "percent", "age", "ages", "year", "years", "team",
    "group", "foundation", "project", "committee", "organization", "research",
    "analysis", "results", "sample", "participants", "people", "children",
    "patients", "adults", "survey", "interview", "model", "scale", "score",
    "regression", "factor", "response", "responses", "total", "mean",
    "standard", "deviation", "appendix", "university", "department", "general",
    "wave", "waves", "item", "items", "section", "evidence", "information",
    "findings", "method", "methods", "design", "purpose", "objective",
    "approach", "example", "context", "participant", "respondent",
    "respondents", "order", "course", "support",
}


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
        name = m.group(1)
        # Exclude common words / months so prose like "However, ..." does not
        # become a fake "surname" that would later keep a junk row alive.
        if name.lower() not in COMMON_WORDS:
            surnames.add(name)
    return surnames


def _base_token(token):
    """Strip a trailing possessive "'s" / "’s" from a candidate surname.

    Only a possessive suffix is stripped, so a surname that genuinely ends in
    "s" (Hughes, Jones, Matthews) is left intact.
    """
    for suffix in ("'s", "'S", "’s", "’S"):
        if token.endswith(suffix):
            return token[:-2]
    return token


def _classify(citation_text, surnames):
    """Return 'drop' / 'keep' for one orphan-citation cell.

    'drop' means the citation is a naive "word (year)" false positive.

    A row is dropped only when it is clearly not a real citation: the year is
    implausible, or the single word is a common non-name word (or month).  A
    single word that is neither a known surname nor a common word is kept
    conservatively, because it may be a genuine citation to an author who is
    cited in the text but missing from the reference list (a real orphan).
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
        # A real author surname (from the report's reference list) -> keep it.
        return "keep"
    if base.lower() in COMMON_WORDS:
        # A common word / month, e.g. "File (2020)", "The (2002)",
        # "November (2025)" - a naive false positive.
        return "drop"
    # A single isolated word that is neither a known surname nor a common word.
    # It may be a genuine orphan citation, so keep it conservatively.
    return "keep"


def filter_report(report_html):
    """Remove naive false-positive orphan citations from a report.

    Returns ``(new_html, removed, kept)`` where ``removed``/``kept`` are the
    lists of citation strings that were removed / left in place.

    The orphan-citation *count* in the report's free-text summary is updated to
    match the number of rows left, but only when something was actually removed
    (so a markup change cannot make it claim "0 orphan citations" while rows
    still remain).  The module's traffic-light colour is NOT recomputed here.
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

    # Never rewrite counts when markup drift leaves rows unaccounted for.
    raw = len(kept) + len(removed)
    if (len(re.findall("No matching reference", report_html, re.I)) != raw
            or any(int(n) != raw for n in ORPHAN_COUNT.findall(report_html))):
        raise ValueError("Orphan count and reference rows disagree. Check the report format.")
    if removed:
        new_html = update_count(new_html, len(kept))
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
    failed = False
    for report in args.reports:
        if not report.exists():
            failed = True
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
            **filter_summary(removed, kept),
        })
        print(f"{report}: removed {len(removed)} naive false-positive orphan "
              f"citations, kept {len(kept)}.  Wrote {out}")

    if args.write_json:
        out = Path(args.write_json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summaries, indent=2, ensure_ascii=False),
                       encoding="utf-8")
        print(f"Wrote summary {out}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
