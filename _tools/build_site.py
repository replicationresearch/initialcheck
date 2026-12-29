"""Build the browseable R2 initial-check site from the committed `results/`.

Scans `results/<submission-id>/`, copies each checked submission into the output
site tree, and generates:
  * `index.html` — list of submissions with colour-coded desk-stage signals,
    titles that link to the manuscript via its DOI, and a per-submission link.
  * `<submission-id>/index.html` — an interactive page per submission with a
    "JSON" download button, a rendered editorial assessment (downloadable .md),
    and editable, checkbox-filterable email templates (saved locally only).

Runs with plain Python (stdlib). The `markdown` package is used if available to
render the editorial assessment; otherwise it is shown in a plain <pre> block.

Usage:
    python _tools/build_site.py [--results <dir>] [--out <dir>]
        [--base ""] [--logo <path>]
"""
from __future__ import annotations

import argparse
import csv
import html
import hashlib
import io
import json
import re
import shutil
import sys
import urllib.request
from datetime import date
from pathlib import Path

try:
    import markdown as _md
    _MD_AVAILABLE = True
except Exception:  # pragma: no cover
    _MD_AVAILABLE = False

REPO_ROOT = Path(__file__).resolve().parent.parent
_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))
import run_regcheck  # noqa: E402
import ai_disclaimer  # noqa: E402
import check_icons  # noqa: E402
import private_files  # noqa: E402
from findings import load_checklist, normalize_status, read_record
from report_inputs import parse_email, report_files, reprocrowd_label

# ---------------------------------------------------------------------------
# Editors' Google Sheet status sync (same public CSV as replicationresearch.org/about/submissions/)
# ---------------------------------------------------------------------------
SHEET_ID = "1aayvi3FR25suhT_DNPQXsef6YObErgIF1iGP6OS1R-w"
SHEET_TAB = "Submissions"
SHEET_CSV_URL = (
    f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq"
    f"?tqx=out:csv&sheet={SHEET_TAB}"
)
SHEET_CACHE_PATH = _TOOLS_DIR / "sheet_status_cache.json"

_TERMINAL_DECLINED_RE = re.compile(r"\b(declined|rejected|desk\s+reject)\b", re.IGNORECASE)
_TERMINAL_WITHDRAWN_RE = re.compile(r"\bwithdrawn\b", re.IGNORECASE)


def _bare_doi(raw: str) -> str:
    s = (raw or "").strip()
    s = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", s, flags=re.IGNORECASE)
    return s if re.match(r"^10\.\d{4,}/\S+$", s) else ""


def _classify_sheet_row(row: dict) -> dict:
    """Return public-only status metadata for one Google Sheet row.

    Mirrors replicationresearch.org/about/submissions/ (fetch.py + build.py):
    never exposes internal free-text 'Stage' or 'Notes' strings.
    """
    stage = (row.get("Stage") or "").strip()
    stage_l = stage.lower()
    stage_web = (row.get("Stage website") or "").strip()
    stage_web_l = stage_web.lower()
    pub_doi = _bare_doi(row.get("Published DOI") or "")

    if stage_l == "published" or pub_doi or stage_web_l == "published":
        bucket = "published"
    elif stage_l.startswith("withdrawn") or _TERMINAL_WITHDRAWN_RE.search(stage_web):
        bucket = "withdrawn"
    elif "reject" in stage_l or "declin" in stage_l or _TERMINAL_DECLINED_RE.search(stage_web):
        bucket = "declined"
    else:
        bucket = "underReview"

    return {
        "bucket": bucket,
        "stage_website": stage_web if bucket == "underReview" else "",
        "published_doi": pub_doi if bucket == "published" else "",
    }


def _trim_status_note(label: str, raw: str) -> str:
    s = (raw or "").strip()
    if not s or s.lower() == label.lower():
        return ""
    m = re.match(r"^(?:under\s+review|with\s+authors?)\s*\((.+)\)$", s, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return s


def _stage_style_key(bucket: str, stage_web: str) -> tuple:
    """Map (bucket, Stage website) -> (css_class, label, detail_note),
    matching https://www.replicationresearch.org/about/submissions/."""
    if bucket == "published":
        return ("cur-published", "Published", "")
    if bucket == "declined":
        return ("cur-declined", "Declined", "")
    if bucket == "withdrawn":
        return ("cur-withdrawn", "Withdrawn", "")
    s = (stage_web or "").strip()
    sl = s.lower()
    if "copy" in sl:
        note = "" if sl in ("copy-editing", "copy editing") else s
        return ("cur-copyedit", "Copy-editing", note)
    if "author" in sl or "revision" in sl:
        return ("cur-withauthor", "With author(s)", _trim_status_note("With author(s)", s))
    if "assessment" in sl or not s:
        note = "" if (not s or sl == "initial editorial assessment") else s
        return ("cur-assessment", "Initial editorial assessment", note)
    return ("cur-inreview", "Under review", _trim_status_note("Under review", s))


def current_status_cell(info: dict | None) -> tuple:
    """Return (html_cell, sort_label) for the 'Current status' column."""
    if not info:
        return ('<span class="cur-status cur-unknown">—</span>', "")
    bucket = info.get("bucket", "")
    stage_web = info.get("stage_website", "")
    pub_doi = info.get("published_doi", "")
    css_cls, label, note = _stage_style_key(bucket, stage_web)
    if bucket == "published" and pub_doi:
        href = f"https://doi.org/{html.escape(pub_doi)}"
        badge = (
            f'<a class="cur-status {css_cls}" href="{href}" target="_blank" '
            f'rel="noopener" title="Open published article ({html.escape(pub_doi)})">'
            f'{html.escape(label)} &#8599;</a>'
        )
    else:
        badge = f'<span class="cur-status {css_cls}">{html.escape(label)}</span>'
    if note:
        badge += f'<span class="signal-note">{html.escape(note)}</span>'
    sort_val = f"{label} {note}".strip()
    return badge, sort_val


def load_sheet_statuses(sheet_url: str = SHEET_CSV_URL, cache_path: Path = SHEET_CACHE_PATH,
                        fetch: bool = True, update_cache: bool = False) -> dict:
    """Fetch public submission statuses from the editors' Google Sheet CSV,
    falling back to the committed public-only cache if offline."""
    statuses = {}
    if fetch and sheet_url:
        try:
            req = urllib.request.Request(
                sheet_url,
                headers={"User-Agent": "R2-initialcheck-bot/1.0 (+https://www.replicationresearch.org/initialcheck/)"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw_csv = resp.read().decode("utf-8-sig")
            rows = csv.DictReader(io.StringIO(raw_csv))
            fields = rows.fieldnames or []
            required = {"ID", "Stage", "Stage website", "Published DOI"}
            if not required.issubset(fields) or any(fields.count(name) != 1 for name in required):
                raise ValueError("Missing or duplicate status columns")
            for row in rows:
                sub_id = (row.get("ID") or "").strip()
                if not sub_id.isdigit():
                    continue
                key = str(int(sub_id))
                if key in statuses or any(row[field] is None for field in required):
                    raise ValueError(f"Duplicate or truncated status row for {key}")
                statuses[key] = _classify_sheet_row(row)
            if statuses:
                print(f"Loaded {len(statuses)} submission status(es) from editors' Google Sheet.")
                if update_cache and cache_path:
                    cache_path.write_text(
                        json.dumps(dict(sorted(statuses.items(), key=lambda kv: int(kv[0]))),
                                   indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8",
                    )
                return statuses
        except Exception as exc:
            print(f"Warning: Google Sheet status fetch failed ({exc}); falling back to cache.", file=sys.stderr)
    if cache_path and cache_path.exists():
        cached = read_record(cache_path)
        if not isinstance(cached, dict) or not cached or any(
            not key.isdecimal() or str(int(key)) != key or not isinstance(info, dict)
            or info.get("bucket") not in ("published", "declined", "withdrawn", "underReview")
            or any(not isinstance(info.get(field, ""), str) for field in ("published_doi", "stage_website"))
            for key, info in cached.items()
        ):
            raise ValueError(f"Invalid status cache: {cache_path}")
        print(f"Using cached submission statuses from {cache_path} ({len(cached)} entries).")
        return cached
    return {}


# ---------------------------------------------------------------------------
# Desk-stage signal normalisation
# ---------------------------------------------------------------------------
SIGNAL_LABELS = {
    "CLEARLY_WITHIN_SCOPE_FOR_REVIEW": "Clearly within scope for review",
    "WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW": "Within scope: minor revision before review",
    "WITHIN_SCOPE_BUT_SEND_BACK_FOR_DATA_AND_CODE": "Within scope: send back for data and code",
    "WITHIN_SCOPE_PENDING_DISCIPLINE_DECISION": "Within scope: pending discipline decision",
    "BORDERLINE_SCOPE_OR_TRANSPARENCY": "Borderline scope or transparency",
}
SIGNAL_COLORS = {
    "CLEARLY_WITHIN_SCOPE_FOR_REVIEW": "green",
    "WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW": "green",
    "WITHIN_SCOPE_BUT_SEND_BACK_FOR_DATA_AND_CODE": "amber",
    "WITHIN_SCOPE_PENDING_DISCIPLINE_DECISION": "amber",
    "BORDERLINE_SCOPE_OR_TRANSPARENCY": "red",
}

STATUS_COLORS = {
    "MET": "green",
    "REVISE": "amber",
    "BEFORE": "amber",
    "PARTLY": "amber",
    "PARTIAL": "amber",
    "LATER": "blue",
    "AFTER": "blue",
    "NOT": "red",
    "NOT MET": "red",
    "FAIL": "red",
    "NOTCHK": "gray",
    "NOT CHECKED": "gray",
    "N/A": "gray",
}

STATUS_LEGEND_HTML = (
    '<div class="status-legend" aria-label="Status label key">'
    '<span class="status-legend-item"><span class="status status-green">MET</span> Satisfied</span>'
    '<span class="status-legend-item"><span class="status status-amber">REVISE</span> Revise before peer review (desk stage)</span>'
    '<span class="status-legend-item"><span class="status status-blue">LATER</span> Address during peer review</span>'
    '<span class="status-legend-item"><span class="status status-gray">NOT CHECKED</span> Not checked at desk stage</span>'
    '<span class="status-legend-item"><span class="status status-gray">N/A</span> Not applicable</span>'
    '</div>'
)


def signal_info(raw: str):
    raw = (raw or "").strip().rstrip(".")
    base, note = raw, ""
    if "(" in raw:
        base, note = raw.split("(", 1)
        base = base.strip()
        note = note.rstrip(")").strip()
    key = base.upper().strip()
    label = SIGNAL_LABELS.get(key, base)
    color = SIGNAL_COLORS.get(key, "neutral")
    return label, color, note


def status_color(status: str) -> str:
    s = normalize_status(status)
    return STATUS_COLORS.get(s, "neutral")


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def url_enc(p: str) -> str:
    from urllib.parse import quote
    return quote(p, safe="/")


def desk_signal_raw(findings: dict) -> str:
    for line in findings.get("summary", []):
        m = re.search(r"Desk-stage signal:\s*(.+)", str(line))
        if m:
            return m.group(1).strip()
    return ""


def extract_title(outcomes_html: str) -> str:
    m = re.search(r'<p class="r2-subtitle">([^<]+)</p>', outcomes_html)
    if m:
        return html.unescape(m.group(1)).strip()
    m = re.search(r"<title>Initial checks\s*-\s*([^<]+)</title>", outcomes_html)
    if m:
        return html.unescape(m.group(1)).strip()
    return ""


def extract_date(path: Path) -> str:
    ea = path / "Editorial_Assessment.md"
    if ea.exists():
        t = ea.read_text(encoding="utf-8")
        m = re.search(r"\*\*Assessment date:\*\*[ \t]*(\d{4}-\d{2}-\d{2})\b", t)
        if m:
            return m.group(1).strip()
    oc = path / "OUTCOMES.html"
    if oc.exists():
        m = re.search(r'r2-meta-date">([^<]+)</div>\s*<div>([^<]+)</div>', oc.read_text(encoding="utf-8"))
        if m:
            return m.group(2).strip()
    return "Unknown"


# ---------------------------------------------------------------------------
# Markdown rendering
# ---------------------------------------------------------------------------
def md_to_html(text: str) -> str:
    if _MD_AVAILABLE:
        try:
            return _md.markdown(
                text, extensions=["tables", "fenced_code", "nl2br", "sane_lists"]
            )
        except Exception:
            pass
    return "<pre>" + html.escape(text) + "</pre>"


# ---------------------------------------------------------------------------
# Email parsing (Option A / Option B, numbered issues)
# ---------------------------------------------------------------------------
def split_issues(body: str):
    lines = body.splitlines()
    starts = [i for i, ln in enumerate(lines) if re.match(r"^\s*\d+\.\s", ln)]
    if not starts:
        return {"intro": body.strip(), "issues": [], "outro": ""}
    intro = "\n".join(lines[:starts[0]]).strip()
    issues = []
    outro = ""
    for j, s in enumerate(starts):
        if j + 1 < len(starts):
            end = starts[j + 1]
        else:
            end = len(lines)
            for k in range(s, len(lines)):
                if not lines[k].strip():
                    end = k
                    break
            outro = "\n".join(lines[end:]).strip()
        issues.append({"text": "\n".join(lines[s:end]).strip()})
    return {"intro": intro, "issues": issues, "outro": outro}


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------
def signal_badge(label: str, color: str):
    return (f'<span class="signal signal-{html.escape(color)}">'
            f'{html.escape(label)}</span>')


def signal_cell(label: str, color: str, note: str = ""):
    cell = f'<span class="signal signal-{html.escape(color)}">{html.escape(label)}</span>'
    if note:
        cell += f'<span class="signal-note">{html.escape(note)}</span>'
    return cell


def find_reports(path: Path):
    links = [("ANNOTATED_manuscript.html", "Annotated manuscript"),
             ("OUTCOMES.html", "Full outcomes summary")]
    return [(rel, name) for rel, name in links if (path / rel).is_file()] + report_files(path)


def extract_provenance(outcomes_html: str) -> dict:
    """Pull the build provenance (submission, date, agent, model, prompter)."""
    meta = {}
    m = re.search(r'r2-meta-date">([^<]+)</div>\s*<div>([^<]+)</div>', outcomes_html)
    if m:
        meta["Submission"] = m.group(1).strip()
        meta["Date"] = m.group(2).strip()
    for m in re.finditer(r'<span class="r2-meta-key">([^<]+)</span>\s*([^<]+)', outcomes_html):
        meta[m.group(1).strip()] = html.unescape(m.group(2)).strip()
    return meta


def locate_report(path: Path, fname: str) -> str:
    key = Path(fname)
    if key.is_absolute() or ".." in key.parts:
        return ""
    if fname == "regcheck_report.html":
        return _regcheck_report_rel(path)
    matches = []
    for p in path.rglob("*"):
        rel = p.relative_to(path)
        if p.name != key.name or not p.is_file() or re.fullmatch(r"v\d+", rel.parts[0], re.I):
            continue
        if any(private_files.is_private(part) for part in rel.parts):
            continue
        if rel == key:
            return rel.as_posix()
        if len(key.parts) == 1:
            matches.append(rel.as_posix())
    return matches[0] if len(matches) == 1 else ""


def _regcheck_result(path: Path) -> dict:
    for cand in (path / "regcheck" / "regcheck_result.json", path / "metacheck_run" / "regcheck_result.json"):
        if cand.exists():
            return read_json(cand)
    return {}


def _regcheck_report_rel(path: Path) -> str:
    for rel in ("regcheck/regcheck_report.html", "metacheck_run/regcheck_report.html"):
        if (path / rel).exists():
            return rel
    return ""


def regcheck_setup_banner(path: Path) -> str:
    """Return a prominent RegCheck.app setup-required notice when API key is missing."""
    return run_regcheck.regcheck_setup_banner_from_dir(path, heading_id="regcheck-setup-required")


def checks_summary_html(path: Path, asset_prefix: str = "../") -> str:
    """Per-tool brief results, from summaries.json (plus auto RegCheck row if present)."""
    sj = read_json(path / "summaries.json")
    rc_data = _regcheck_result(path)
    is_rc_setup = rc_data.get("status") == "skipped_no_api_key"
    rc_rel = _regcheck_report_rel(path)
    rc_report_exists = bool(rc_rel)
    if not sj and not rc_report_exists:
        return ""
    rows = []
    saw_rc = False
    for fname, result in (sj or {}).items():
        href = url_enc(locate_report(path, fname))
        rc_label = reprocrowd_label(Path(fname).as_posix())
        fname = Path(fname).name
        label = fname
        if rc_label:
            label = rc_label
        elif fname.startswith("chetameck_report_"):
            label = "ChetaMeck"
        elif fname.startswith("metacheck_server_report"):
            label = "Metacheck (remote server)"
        elif fname.startswith("plagiarism_report_"):
            label = "Plagiarism / text overlap"
        elif fname.startswith("regcheck_report"):
            label = "RegCheck (preregistration comparison)"
            saw_rc = bool(href)
            result = run_regcheck.report_summary(rc_data, str(result))
        elif fname.startswith("metacheck_ref_consistency"):
            label = "Reference consistency (metacheck)"
        elif fname.startswith("REPROAI_REPORT"):
            label = "ReproAI reproducibility"
        elif fname.startswith("REPROCROWD") or "reprocrowd" in fname.lower():
            label = "ReproCrowd reproducibility"
        elif fname.startswith("AUSGABE"):
            label = "SPSS output (author)"
        res_html = html.escape(str(result))
        if fname.startswith("regcheck_report") and is_rc_setup:
            res_html = '<span class="status status-amber">SETUP REQUIRED</span> ' + res_html
        icon = check_icons.icon_img("reprocrowd" if rc_label else check_icons.engine_for_filename(fname),
                                    asset_prefix=asset_prefix)
        cell_inner = f'<span class="chk-cell">{icon}<a href="{href}" target="_blank">{html.escape(label)}</a></span>' if icon else f'<a href="{href}" target="_blank">{html.escape(label)}</a>'
        if not href:
            cell_inner = f"{html.escape(label)} (report unavailable)"
        rows.append(
            f'<tr><td>{cell_inner}</td>'
            f'<td>{res_html}</td></tr>')
    if rc_report_exists and not saw_rc:
        rc_sum = str(rc_data.get("summary_text") or "See the report for details.").strip()
        rc_html = html.escape(rc_sum)
        if is_rc_setup:
            rc_html = '<span class="status status-amber">SETUP REQUIRED</span> ' + rc_html
        rc_icon = check_icons.icon_img("regcheck", asset_prefix=asset_prefix)
        rows.append(
            f'<tr><td><span class="chk-cell">{rc_icon}<a href="{url_enc(rc_rel)}" target="_blank">'
            'RegCheck (preregistration comparison)</a></span></td>'
            f'<td>{rc_html}</td></tr>')
    return ('<table><thead><tr><th>Check</th><th>Brief result</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


def slug(text: str) -> str:
    s = re.sub(r'[^A-Za-z0-9]+', '-', str(text)).strip('-').lower()
    return s or 'section'


def outcomes_html(findings: dict) -> list:
    """The findings.json 'outcomes' sections (Results / key finding / …), each with an anchor."""
    oc = findings.get("outcomes", [])
    out = []
    for o in oc:
        title = str(o.get("title", ""))
        items = o.get("items", [])
        lis = "".join(f"<li>{html.escape(str(i))}</li>" for i in items)
        anchor = slug(title)
        html_block = f'<h2 id="{anchor}">{html.escape(title)}</h2><ul>{lis}</ul>'
        out.append({"anchor": anchor, "title": title, "html": html_block})
    return out


def _discover_code_scripts(path: Path, already_seen: set) -> list:
    """Return [(rel_posix, label), ...] for reusable .R and .py scripts written
    for this check (excluding sub-version folders v2/, v3/, ... and __pycache__)."""
    found = []
    for p in sorted(path.rglob("*")):
        if not p.is_file() or p.suffix not in (".R", ".r", ".py"):
            continue
        rel_parts = p.relative_to(path).parts
        if not rel_parts:
            continue
        if re.match(r"^v\d+$", rel_parts[0], re.IGNORECASE):
            continue
        if "__pycache__" in rel_parts or "ReproCrowd check" in rel_parts or p.name.startswith("_"):
            continue
        rel = p.relative_to(path).as_posix()
        if rel in already_seen:
            continue
        lang = "R" if p.suffix.lower() == ".r" else "Python"
        folder_note = f" ({rel_parts[0]})" if len(rel_parts) > 1 else ""
        found.append((rel, f"Reusable {lang} script: {p.name}{folder_note}"))
    return found


def document_links(path: Path, reports, asset_prefix: str = "../") -> str:
    """Documents & reports list, including forms, machine-readable files, and reusable R/Python code."""
    items = []
    seen = set()
    if (path / "manuscript.pdf").exists():
        items.append('<li><a href="manuscript.pdf" target="_blank">Manuscript (PDF)</a></li>')
        seen.add("manuscript.pdf")
    for rel, lbl in reports:
        seen.add(rel)
        icon = check_icons.icon_img(check_icons.engine_for_filename(rel), asset_prefix=asset_prefix)
        inner = f'<span class="chk-cell">{icon}<a href="{url_enc(rel)}" target="_blank">{html.escape(lbl)}</a></span>' if icon else f'<a href="{url_enc(rel)}" target="_blank">{html.escape(lbl)}</a>'
        items.append(f'<li>{inner}</li>')
    extra = [
        ("regcheck/regcheck_result.json", "RegCheck results (JSON)"),
        ("Initial Checks _ R2 (FILLED).docx", "Initial-checks form (filled)"),
        ("Initial Checks _ R2 (blank template).docx", "Initial-checks form (blank)"),
        ("Email_to_authors.txt", "E-mail templates (text)"),
        ("findings.json", "Findings (machine-readable)"),
    ]
    for rel, lbl in extra:
        if (path / rel).exists():
            seen.add(rel)
            items.append(f'<li><a href="{url_enc(rel)}" target="_blank">{html.escape(lbl)}</a></li>')
    rev_dir = path / "Pre-Review Revision"
    if rev_dir.exists():
        rev_labels = {
            "Manuscript with changes tracked.docx": "Revised manuscript (tracked changes)",
            "SPSS output with syntax.spv": "SPSS output (.spv)",
            "AUSGABE.htm": "SPSS output (HTML export)",
            "GPower protocol.rtf": "G*Power protocol",
            "Supplementary Materials.docx": "Supplementary materials (revision)",
        }
        for f in sorted(rev_dir.iterdir()):
            if f.is_file() and not private_files.is_private(f.name):
                rel = f.relative_to(path).as_posix()
                seen.add(rel)
                items.append(f'<li><a href="{url_enc(rel)}" target="_blank">{html.escape(rev_labels.get(f.name, f.name))}</a></li>')
    syn_dir = path / "Synthetic data"
    if syn_dir.exists():
        syn_labels = {
            "SYNTHETIC_DATA_GENERATION.html": "Synthetic dataset — generation & verification",
            "synthetic_data.csv": "Synthetic dataset (CSV)",
            "synthetic_data.R": "Synthetic data — R analysis & verification script",
            "synthetic_data_spss.sps": "Synthetic data — SPSS syntax",
            "generate_synthetic.py": "Synthetic data — generator (Python)",
            "verify_synthetic.py": "Synthetic data — verification script",
            "synthetic_targets.py": "Synthetic data — target statistics",
        }
        for f in sorted(syn_dir.iterdir()):
            if f.is_file():
                rel = f.relative_to(path).as_posix()
                seen.add(rel)
                items.append(f'<li><a href="{url_enc(rel)}" target="_blank">{html.escape(syn_labels.get(f.name, f.name))}</a></li>')
    for rel, lbl in _discover_code_scripts(path, seen):
        seen.add(rel)
        items.append(f'<li><a href="{url_enc(rel)}" target="_blank">{html.escape(lbl)}</a></li>')
    return '<ul class="doc-list">' + "".join(items) + "</ul>"


# ---------------------------------------------------------------------------
# R2 site styling & chrome (matching https://www.replicationresearch.org/)
# ---------------------------------------------------------------------------
FEEDBACK_FORM_URL = (
    "https://docs.google.com/forms/d/e/"
    "1FAIpQLSdz_H-M_wVlVyvcDJLoD32TO5Mtj08wKOiwfhNmC-0ANU9vjQ/viewform"
)

CSS = """
:root{--accent:#009dd0;--accent-dark:#00769c;--accent-deep:#006080;--accent-soft:#e6f5fa;
  --ink:#1c2733;--ink-soft:#4a5866;--muted:#75828f;--rule:#e3e8ed;--rule-blue:#cfe8f2;
  --bg:#ffffff;--bg-alt:#f6f8fa;
  --green:#1b7f4b;--green-soft:#e5f4ea;--amber:#a86a00;--amber-soft:#fdf3e0;
  --blue:#1d6fa5;--blue-soft:#e8f2fa;
  --red:#b3352b;--red-soft:#fbe9e7;--gray:#5b6570;--gray-soft:#eef1f3;
  --shadow:0 1px 2px rgba(28,39,51,.06),0 4px 16px rgba(28,39,51,.07);--radius:10px;
  --serif:"Source Serif 4","Charter",Cambria,Georgia,serif;
  --sans:"Source Sans 3",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
html,body{margin:0;padding:0}
body{font-family:var(--sans);font-size:16.5px;line-height:1.62;color:var(--ink);
  background:var(--bg);-webkit-font-smoothing:antialiased;overflow-x:clip;}
img{max-width:100%;height:auto;}
a{color:var(--accent-deep);text-decoration:none;font-weight:600;}
a:hover{color:var(--accent);text-decoration:underline;}
h1,h2,h3,h4{font-family:var(--serif);line-height:1.25;color:var(--ink);}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px;}
.skip-link{position:absolute;left:-9999px;top:0;background:var(--accent);color:#fff;padding:.5rem 1rem;z-index:1000;}
.skip-link:focus{left:0;}

/* Red top-right "Work in progress" corner ribbon */
.wip-ribbon-wrap{position:fixed;top:0;right:0;width:150px;height:150px;overflow:hidden;pointer-events:none;z-index:999;}
.wip-ribbon{position:absolute;top:34px;right:-42px;width:200px;padding:6px 0;background:#c62828;color:#fff;
  text-align:center;font-size:.7rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;
  transform:rotate(45deg);box-shadow:0 2px 6px rgba(0,0,0,.25);
  border-top:1px solid rgba(255,255,255,.3);border-bottom:1px solid rgba(255,255,255,.3);}

/* Dark sticky top navigation bar (matching replicationresearch.org) */
.site-header{position:sticky;top:0;z-index:50;background:rgba(38,45,52,.97);
  backdrop-filter:blur(8px);border-bottom:1px solid #1b2127;}
.header-inner{max-width:1400px;display:flex;align-items:center;gap:1.5rem;min-height:72px;padding-right:108px;}
.brand{flex-shrink:0;display:inline-flex;align-items:center;gap:.6rem;color:#fff;text-decoration:none;}
.brand:hover{text-decoration:none;opacity:.94;}
.brand img{max-height:42px;width:auto;display:block;}
.site-nav{margin-left:auto;}
.site-nav>ul{list-style:none;display:flex;align-items:center;gap:.25rem;margin:0;padding:0;flex-wrap:wrap;}
.site-nav>ul>li{position:relative;}
.site-nav a:not(.btn){display:block;padding:.45rem .75rem;color:#c9d4de;font-weight:600;font-size:.94rem;border-radius:6px;}
.site-nav a:not(.btn):hover{color:#fff;background:rgba(255,255,255,.1);text-decoration:none;}
.site-nav a.nav-active:not(.btn){color:#fff;background:rgba(0,157,208,.26);}
.nav-cta{margin-left:.45rem;}
.site-nav .nav-journal a{font-size:.82rem;font-weight:500;color:#8ba2b5;}
.site-nav .nav-journal a:hover{color:#fff;}
.nav-toggle,.nav-toggle-label{display:none;}

/* Buttons (matching replicationresearch.org pills + tool buttons) */
.btn{display:inline-block;padding:.5rem 1.1rem;border-radius:999px;font-weight:600;font-size:.9rem;
  border:1.5px solid var(--accent);background:var(--accent-soft);color:var(--accent-dark);
  cursor:pointer;text-decoration:none !important;transition:all .15s ease;}
.btn:hover{background:var(--accent);color:#fff !important;}
.btn-primary{background:var(--accent);color:#fff !important;border-color:var(--accent);}
.btn-primary:hover{background:var(--accent-dark);border-color:var(--accent-dark);color:#fff !important;}
.btn.ghost,.btn-ghost{background:#fff;border-color:var(--accent);color:var(--accent-deep) !important;}
.btn.ghost:hover,.btn-ghost:hover{background:var(--accent-soft);color:var(--accent-dark) !important;}
.btn-sm{padding:.36rem .85rem;font-size:.84rem;}

/* Hero & page header (above the blue rule, with check badges on the right) */
.hero{background:linear-gradient(160deg,#f2f7fb 0%,#ffffff 58%,var(--accent-soft) 135%);
  border-bottom:3px solid var(--accent);padding:2.6rem 0 2.1rem;margin-bottom:1.2rem;}
.hero-inner{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:1.4rem 2rem;}
.hero-main{flex:1 1 460px;min-width:0;}
.hero-kicker{text-transform:uppercase;letter-spacing:.12em;font-size:.76rem;font-weight:700;
  color:var(--accent-deep);margin:0 0 .5rem;}
.hero h1{font-size:clamp(1.85rem,3.6vw,2.55rem);margin:0 0 .65rem;font-weight:700;}
.hero-lead{font-size:1.05rem;color:var(--ink-soft);margin:0 0 1.2rem;max-width:66ch;}
.hero-actions{display:flex;flex-wrap:wrap;gap:.65rem;align-items:center;}

.r2-header{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:1rem 1.5rem;
  padding:1.6rem 0 1.05rem;border-bottom:3px solid var(--accent);margin-bottom:.8rem;}
.r2-header-main{display:flex;flex-direction:column;align-items:flex-start;min-width:0;flex:1 1 360px;}
.r2-check-badges{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:flex-end;gap:.5rem;
  margin-left:auto;padding-bottom:.1rem;}
.chk-badge{display:inline-flex;flex-direction:column;align-items:center;gap:.2rem;padding:.35rem .48rem;
  border:1px solid var(--rule-blue);border-radius:.5rem;background:rgba(255,255,255,.92);color:var(--ink);
  text-decoration:none;transition:transform .14s ease,border-color .14s ease,box-shadow .14s ease;}
.chk-badge:hover{transform:translateY(-2px);border-color:var(--accent);background:#fff;
  box-shadow:0 3px 10px rgba(0,118,156,.15);text-decoration:none;color:var(--accent-dark);}
.chk-badge img{height:38px;width:auto;max-width:44px;object-fit:contain;display:block;}
.chk-badge-mono{height:38px;min-width:38px;padding:0 .35rem;display:inline-flex;align-items:center;justify-content:center;
  border-radius:.3rem;background:var(--accent-soft);color:var(--accent-dark);font-weight:800;font-size:.76rem;letter-spacing:.02em;}
.chk-badge span{font-size:.7rem;font-weight:700;line-height:1.1;white-space:nowrap;}
.r2-brand h1{font-family:var(--serif);font-size:1.7rem;line-height:1.2;margin:0 0 .25rem;color:var(--ink);font-weight:700;}
.r2-kicker{color:var(--accent-deep);font-size:.86rem;margin:0 0 .4rem;font-weight:600;}
.r2-kicker a{color:var(--accent-deep);text-decoration:none;}
.r2-kicker a:hover{text-decoration:underline;}
.r2-id{color:var(--ink-soft);font-size:.92rem;margin:.2rem 0 0;}
.r2-provenance{display:flex;flex-wrap:wrap;gap:.3rem 1.2rem;margin:.5rem 0 0;font-size:.82rem;color:var(--ink-soft);}
.r2-provenance .prov-key{font-weight:700;color:var(--accent-dark);text-transform:uppercase;letter-spacing:.03em;font-size:.68rem;margin-right:.3rem;}
.r2-description{margin:.9rem 0 1.2rem;max-width:78ch;line-height:1.65;color:var(--ink-soft);}

/* Cards & content sections (About / How to pages) */
.card-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:1rem;margin:1rem 0 1.5rem;}
.card{background:#fff;border:1px solid var(--rule);border-radius:var(--radius);padding:1.15rem 1.25rem;
  box-shadow:0 1px 3px rgba(28,39,51,.05);}
.card h3{margin:0 0 .45rem;font-size:1.05rem;color:var(--ink);}
.card p{margin:0;color:var(--ink-soft);font-size:.94rem;}
.engine-head{display:flex;align-items:center;gap:.75rem;margin-bottom:.55rem;}
.engine-head img{height:38px;width:auto;max-width:44px;object-fit:contain;flex-shrink:0;}
.engine-head h3{margin:0;}
.engine-sub{font-size:.8rem;color:var(--muted);display:block;font-family:var(--sans);font-weight:600;}
.tag-upcoming{display:inline-block;padding:.1rem .48rem;border-radius:999px;font-size:.7rem;font-weight:700;
  background:var(--amber-soft);color:var(--amber);margin-left:.35rem;vertical-align:middle;}
.callout{background:var(--bg-alt);border:1px solid var(--rule);border-left:4px solid var(--accent);
  border-radius:6px;padding:1rem 1.2rem;margin:1rem 0 1.4rem;}
.callout.warn{background:#fff7e6;border-color:#f0c36d;border-left-color:#d98e04;color:#3d2c00;}
.callout h3{margin:0 0 .35rem;font-size:1rem;color:inherit;}
.callout p{margin:.3rem 0 0;font-size:.94rem;}
.step-list{counter-reset:steps;list-style:none;padding:0;margin:1rem 0 1.6rem;display:flex;flex-direction:column;gap:.85rem;}
.step-list>li{position:relative;padding:1rem 1.15rem 1rem 3.5rem;background:#fff;border:1px solid var(--rule);
  border-radius:var(--radius);box-shadow:0 1px 2px rgba(28,39,51,.04);}
.step-list>li::before{counter-increment:steps;content:counter(steps);position:absolute;left:1rem;top:1rem;
  width:1.85rem;height:1.85rem;border-radius:50%;background:var(--accent);color:#fff;font-weight:700;
  font-size:.9rem;display:flex;align-items:center;justify-content:center;font-family:var(--sans);}
.step-list>li h3{margin:0 0 .35rem;font-size:1.05rem;color:var(--ink);}
.step-list>li p{margin:.35rem 0;color:var(--ink-soft);font-size:.95rem;}
.cite-list{list-style:none;padding:0;margin:.8rem 0 1.5rem;display:flex;flex-direction:column;gap:.65rem;}
.cite-list li{padding:.75rem 1rem;background:var(--bg-alt);border:1px solid var(--rule);border-radius:8px;
  font-size:.93rem;line-height:1.55;}
.prompt-box{position:relative;}
.prompt-box pre{margin:.5rem 0 0;white-space:pre-wrap;}
.copy-bar{display:flex;justify-content:space-between;align-items:center;gap:.5rem;margin-top:.5rem;}

/* Decision tree (How to page) */
.dtree{background:var(--bg-alt);border:1px solid var(--rule);border-radius:var(--radius);
  padding:1.2rem 1.3rem;margin:1.2rem 0 1.6rem;}
.dtree-head{display:flex;justify-content:space-between;align-items:center;gap:.8rem;margin-bottom:.75rem;flex-wrap:wrap;}
.dtree-q{margin:0;font-family:var(--serif);font-size:1.12rem;color:var(--ink);font-weight:700;}
.dtree-reset{background:none;border:none;color:var(--accent-dark);font-family:var(--sans);font-size:.86rem;
  font-weight:600;cursor:pointer;padding:.2rem .4rem;text-decoration:underline;}
.dtree-reset[hidden]{display:none;}
.dtree-options{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:.8rem;}
.dtree-choice{display:flex;flex-direction:column;align-items:flex-start;text-align:left;gap:.28rem;
  width:100%;padding:.95rem 1.1rem;background:#fff;border:2px solid var(--rule);border-radius:var(--radius);
  cursor:pointer;font-family:var(--sans);color:var(--ink);
  transition:border-color .15s ease,background-color .15s ease,box-shadow .15s ease,transform .12s ease;}
.dtree-choice:hover{border-color:var(--accent);transform:translateY(-1px);box-shadow:0 3px 10px rgba(0,118,156,.1);}
.dtree-choice.active{border-color:var(--accent);background:var(--accent-soft);
  box-shadow:0 0 0 1px var(--accent);}
.dtree-choice strong{font-size:1rem;color:var(--ink);}
.dtree-choice.active strong{color:var(--accent-deep);}
.dtree-choice span{font-size:.88rem;color:var(--ink-soft);line-height:1.45;}
.dtree-sub{margin-top:1.15rem;padding-top:1.05rem;border-top:1px dashed var(--rule-blue);}
.dtree-sub[hidden]{display:none;}
.dtree-hint{margin:.9rem 0 0;font-size:.9rem;color:var(--muted);}
.dtree-hint[hidden]{display:none;}
.dtree-panel{margin:1.2rem 0 1.8rem;}
.dtree-panel[hidden]{display:none;}
.dtree-panel-head{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap;gap:.5rem;
  border-bottom:2px solid var(--accent);padding-bottom:.35rem;margin:0 0 .9rem;}
.dtree-panel-head h2{margin:0;border:none;padding:0;font-family:var(--serif);font-size:1.3rem;color:var(--ink);}
.dtree-badge{font-size:.78rem;font-weight:700;padding:.15rem .55rem;border-radius:999px;
  background:var(--accent-soft);color:var(--accent-deep);}

/* Submission page controls & tables */
.r2-actions{display:flex;gap:.6rem;flex-wrap:wrap;padding:.75rem 0;margin-bottom:.6rem;border-bottom:2px solid var(--accent);}
.r2-versions{display:flex;gap:.5rem;flex-wrap:wrap;align-items:center;padding:.65rem .85rem;
  margin:.4rem 0 .4rem;background:var(--bg-alt);border:1px solid var(--rule-blue);border-left:4px solid var(--accent);
  border-radius:6px;font-size:.86rem;}
.r2-versions-label{font-weight:700;color:var(--ink);margin-right:.25rem;}
.ver-pill{display:inline-block;padding:.24rem .68rem;border-radius:999px;border:1px solid var(--accent);
  background:#fff;color:var(--accent-dark);font-weight:700;font-size:.82rem;text-decoration:none;}
.ver-pill:hover{background:var(--accent-soft);text-decoration:none;}
.ver-pill.active{background:var(--accent-dark);border-color:var(--accent-dark);color:#fff;cursor:default;}
main h2{font-family:var(--serif);font-size:1.35rem;color:var(--ink);border-bottom:2px solid var(--accent);
  padding-bottom:.35rem;margin:2.2rem 0 .85rem;}
main h3{font-family:var(--serif);font-size:1.08rem;color:var(--accent-deep);margin:1.35rem 0 .5rem;}
.table-wrap{overflow-x:auto;margin:1rem 0;}
table{border-collapse:collapse;width:100%;margin:1rem 0;}
.table-wrap table{margin:0;}
th,td{border:1px solid var(--rule-blue);padding:.55rem .72rem;text-align:left;vertical-align:top;font-size:.92rem;}
th{background:var(--accent-soft);color:var(--accent-deep);font-weight:700;border-bottom:2px solid var(--accent);}
td:first-child{white-space:nowrap;}
tr:nth-child(even) td{background:var(--bg-alt);}
.note{color:var(--muted);font-size:.9rem;}
.layout{display:flex;gap:2rem;align-items:flex-start;margin-top:1.1rem;}
.toc{width:225px;flex-shrink:0;position:sticky;top:5.4rem;align-self:flex-start;
  max-height:calc(100vh - 6.4rem);overflow-y:auto;
  background:var(--bg-alt);border:1px solid var(--rule);border-radius:8px;padding:.9rem 1rem 1rem;}
.toc h4{margin:.2rem 0 .6rem;font-family:var(--sans);font-size:.72rem;text-transform:uppercase;
  letter-spacing:.08em;color:var(--accent-deep);}
.toc ul{list-style:none;margin:0;padding:0;}
.toc li{margin:.18rem 0;}
.toc a{display:block;font-weight:600;font-size:.89rem;color:var(--accent-deep);text-decoration:none;
  padding:.24rem .5rem;border-left:3px solid transparent;border-radius:0 4px 4px 0;
  transition:background-color .15s ease,border-color .15s ease,color .15s ease;}
.toc a:hover{color:var(--accent);background:rgba(0,157,208,.07);text-decoration:none;}
.toc a.active{background:var(--accent-soft);border-left-color:var(--accent);color:var(--ink);font-weight:700;}
.content{flex:1;min-width:0;}
.content h2[id],.content h3[id]{scroll-margin-top:5.5rem;}
.signal{display:inline-block;padding:.18rem .6rem;border-radius:1rem;font-size:.8rem;font-weight:700;white-space:nowrap;color:#fff;}
.signal-green{background:var(--green);}.signal-amber{background:var(--amber);}
.signal-red{background:var(--red);}.signal-gray,.signal-neutral{background:var(--gray);}
.signal-note{display:block;color:var(--muted);font-size:.78rem;margin-top:.2rem;white-space:normal;}
.cur-status{display:inline-block;padding:.18rem .58rem;border-radius:1rem;font-size:.78rem;
  font-weight:700;white-space:nowrap;text-decoration:none;}
a.cur-status:hover{opacity:.88;text-decoration:none;}
.cur-published{background:#2a8a5f;color:#fff;}
.cur-copyedit{background:#9bbf3a;color:#1c2733;}
.cur-withauthor{background:#c8960c;color:#fff;}
.cur-inreview{background:#f2d46a;color:#1c2733;}
.cur-assessment{background:#4d5762;color:#fff;}
.cur-declined{background:#c1594f;color:#fff;}
.cur-withdrawn{background:#cfd5db;color:#1c2733;}
.cur-unknown{background:var(--gray-soft);color:var(--gray);}
.r2-signals{display:flex;flex-wrap:wrap;gap:.5rem .75rem;align-items:center;margin:.4rem 0 .2rem;}
.r2-signals-sep{color:var(--muted);font-size:.82rem;font-weight:600;}
.status{display:inline-block;padding:.12rem .5rem;border-radius:.3rem;font-size:.78rem;font-weight:700;color:#fff;}
.status-green{background:var(--green);}.status-amber{background:var(--amber);}
.status-blue{background:var(--blue);}.status-red{background:var(--red);}
.status-gray,.status-neutral{background:var(--gray);}
.status-legend{display:flex;flex-wrap:wrap;gap:.45rem 1.1rem;font-size:.83rem;color:var(--ink-soft);
  background:var(--bg-alt);border:1px solid var(--rule);border-radius:6px;padding:.55rem .8rem;margin:.5rem 0 .85rem;align-items:center;}
.status-legend-item{display:inline-flex;align-items:center;gap:.35rem;}
.r2-title{font-family:var(--serif);font-size:1.35rem;line-height:1.3;color:var(--ink);margin:1.2rem 0 .6rem;}
.r2-title a{color:var(--ink);}
.r2-title a:hover{color:var(--accent);text-decoration:underline;}
.summary p{margin:.5rem 0;}
.email-note{color:var(--muted);font-size:.85rem;margin:.2rem 0 .8rem;}
.email-issues{display:flex;flex-direction:column;gap:.25rem;margin:.5rem 0 .8rem;}
.email-issues label{font-size:.9rem;display:flex;align-items:center;gap:.5rem;}
.email-issues input{width:1.05rem;height:1.05rem;}
.email-editor{width:100%;min-height:220px;font-family:ui-monospace,Consolas,"Courier New",monospace;
  font-size:.85rem;line-height:1.5;border:1px solid var(--rule-blue);border-radius:.45rem;padding:.75rem;
  resize:vertical;background:#fcfdfe;color:var(--ink);}
.email-actions{display:flex;gap:.6rem;margin:.6rem 0 1.5rem;flex-wrap:wrap;}
.doc-list{list-style:none;padding:0;margin:.5rem 0;}
.doc-list li{margin:.35rem 0;}
.doc-list a{font-size:.92rem;}
code{background:var(--bg-alt);border:1px solid var(--rule);border-radius:4px;padding:.06rem .32rem;
  font-size:.86em;font-family:ui-monospace,Consolas,"Courier New",monospace;}
pre{background:var(--bg-alt);border:1px solid var(--rule);border-radius:8px;padding:.85rem 1rem;
  overflow:auto;font-size:.85rem;line-height:1.5;}
pre code{background:none;border:none;padding:0;font-size:inherit;}
.assessment h1,.assessment h2,.assessment h3{font-family:var(--serif);color:var(--ink);}
.assessment h1{font-size:1.4rem;border-bottom:2px solid var(--accent);padding-bottom:.3rem;}
.assessment h2{font-size:1.15rem;border-bottom:1px solid var(--rule);}
.assessment table{font-size:.88rem;}
.assessment blockquote{border-left:3px solid var(--accent);margin:0 0 0 .2rem;padding:0 .9rem;color:var(--ink-soft);}
table.sortable th.sortable{cursor:pointer;user-select:none;white-space:nowrap;}
table.sortable th.sortable .arrow{display:inline-block;margin-left:.3rem;font-size:.7rem;opacity:.35;}
table.sortable th.sortable.asc .arrow,table.sortable th.sortable.desc .arrow{opacity:1;}
table.sortable th.sortable.asc .arrow::after{content:"\\25B2";}
table.sortable th.sortable.desc .arrow::after{content:"\\25BC";}

/* Dark footer (matching replicationresearch.org) */
.site-footer{background:#262d34;color:#c6d2dd;margin-top:3.5rem;padding:2.6rem 0 1.8rem;}
.site-footer a{color:#9ec8e8;font-weight:500;}
.site-footer a:hover{color:#fff;}
.footer-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1.6rem;padding-bottom:1.6rem;}
.footer-col h2{font-family:var(--sans);font-size:.76rem;text-transform:uppercase;letter-spacing:.12em;
  color:#8ba2b5;margin:0 0 .7rem;border:none;padding:0;}
.footer-col ul{list-style:none;margin:0;padding:0;}
.footer-col li{margin-bottom:.42rem;font-size:.92rem;}
.footer-meta{border-top:1px solid #35485c;padding-top:1.2rem;font-size:.84rem;color:#8ba2b5;}
.footer-meta p{margin:.25rem 0;}

@media(max-width:980px){
  .header-inner{flex-wrap:wrap;padding-top:.55rem;padding-bottom:.55rem;padding-right:84px;}
  .nav-toggle-label{display:block;margin-left:auto;cursor:pointer;padding:.75rem;}
  .nav-toggle-label span,.nav-toggle-label span::before,.nav-toggle-label span::after{
    display:block;width:24px;height:2.5px;background:#fff;border-radius:2px;position:relative;}
  .nav-toggle-label span::before,.nav-toggle-label span::after{content:"";position:absolute;}
  .nav-toggle-label span::before{top:-7px;}.nav-toggle-label span::after{top:7px;}
  .site-nav{display:none;width:100%;margin:0;}
  .nav-toggle:checked~.site-nav{display:block;}
  .site-nav>ul{flex-direction:column;align-items:stretch;gap:.15rem;padding-bottom:.8rem;}
  .site-nav a:not(.btn){padding:.7rem .75rem;font-size:1rem;}
  .nav-cta{margin:.5rem 0 0;}
}
@media(max-width:820px){
  .layout{flex-direction:column;}
  .toc{width:auto;position:static;max-height:none;overflow:visible;}
}
@media(max-width:640px){
  .wrap{padding:0 16px;}
  .header-inner{padding-right:66px;}
  .r2-check-badges{justify-content:flex-start;margin-left:0;}
  .wip-ribbon-wrap{width:116px;height:116px;}
  .wip-ribbon{top:24px;right:-40px;width:165px;padding:4px 0;font-size:.6rem;}
}
""" + run_regcheck.SETUP_NOTICE_CSS + check_icons.ICON_CSS


def site_css(root_rel: str = "") -> str:
    """Return full CSS with relative @font-face paths for Source Sans 3 & Source Serif 4."""
    fonts = (
        f'@font-face{{font-family:"Source Sans 3";font-style:normal;font-weight:200 900;font-display:swap;'
        f'src:url("{root_rel}assets/fonts/SourceSans3-variable.woff2") format("woff2");}}\n'
        f'@font-face{{font-family:"Source Serif 4";font-style:normal;font-weight:200 900;font-display:swap;'
        f'src:url("{root_rel}assets/fonts/SourceSerif4-variable.woff2") format("woff2");}}\n'
    )
    return fonts + CSS


def render_navbar(root_rel: str = "", active: str = "") -> str:
    """Dark sticky top navigation bar matching https://www.replicationresearch.org/."""
    def cls(key: str) -> str:
        return ' class="nav-active" aria-current="page"' if active == key else ""

    return f"""<a class="skip-link" href="#main">Skip to content</a>
{WIP_RIBBON_HTML}
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{root_rel}index.html" title="R2 Initial Editorial Checks">
      <img src="{root_rel}logo-dark.png?v=green" alt="Replication Research (R2)">
    </a>
    <input type="checkbox" id="nav-toggle" class="nav-toggle" aria-hidden="true">
    <label for="nav-toggle" class="nav-toggle-label" aria-label="Menu"><span></span></label>
    <nav class="site-nav" aria-label="Main navigation">
      <ul>
        <li><a href="{root_rel}index.html"{cls("about")}>About the initial checks</a></li>
        <li><a href="{root_rel}overview.html"{cls("overview")}>Overview</a></li>
        <li><a href="{root_rel}how-to.html"{cls("howto")}>How to</a></li>
        <li class="nav-cta"><a class="btn btn-primary" href="{FEEDBACK_FORM_URL}" target="_blank" rel="noopener">Give feedback</a></li>
        <li class="nav-journal"><a href="https://www.replicationresearch.org/" target="_blank" rel="noopener">R2 Journal &#8599;</a></li>
      </ul>
    </nav>
  </div>
</header>"""


def render_footer(root_rel: str = "") -> str:
    """Dark footer matching https://www.replicationresearch.org/."""
    today = date.today().isoformat()
    return f"""<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <section class="footer-col">
        <h2>Initial checks</h2>
        <ul>
          <li><a href="{root_rel}index.html">About the initial checks</a></li>
          <li><a href="{root_rel}overview.html">Overview (checked submissions)</a></li>
          <li><a href="{root_rel}how-to.html">How to run before submission</a></li>
          <li><a href="{root_rel}TEMPLATE_Initial_Check_Report.html">Blank &amp; worked checklist template (v2.0)</a></li>
          <li><a href="{FEEDBACK_FORM_URL}" target="_blank" rel="noopener">Give feedback</a></li>
        </ul>
      </section>
      <section class="footer-col">
        <h2>Screening tools &amp; resources</h2>
        <ul>
          <li><a href="https://www.scienceverse.org/metacheck/" target="_blank" rel="noopener">MetaCheck (ScienceVerse)</a></li>
          <li><a href="https://github.com/replicationresearch/manuscriptchecker" target="_blank" rel="noopener">ChetaMeck &amp; PlagCheck</a></li>
          <li><a href="https://regcheck.app/" target="_blank" rel="noopener">RegCheck.app</a></li>
          <li><a href="https://github.com/forrtproject/reprocrowd-app" target="_blank" rel="noopener">ReproCrowd</a></li>
          <li><a href="https://www.replicationresearch.org/synth/" target="_blank" rel="noopener">R2 Synthetic Data Generator</a></li>
        </ul>
      </section>
      <section class="footer-col">
        <h2>Replication Research (R2)</h2>
        <ul>
          <li><a href="https://www.replicationresearch.org/" target="_blank" rel="noopener">Journal website</a></li>
          <li><a href="https://www.replicationresearch.org/about/submissions/" target="_blank" rel="noopener">Submission guidelines &amp; funnel</a></li>
          <li><a href="https://doi.org/10.5281/zenodo.17911972" target="_blank" rel="noopener">Assessment form on Zenodo (DOI)</a></li>
          <li><a href="https://github.com/replicationresearch/initialcheck" target="_blank" rel="noopener">Pipeline source on GitHub</a></li>
        </ul>
      </section>
    </div>
    <div class="footer-meta">
      <p>Replication Research (R2) Initial Editorial Checks. Content licensed CC BY 4.0. Last build: {today}.</p>
    </div>
  </div>
</footer>"""

JS_COMMON = """
function cleanPlainEmail(s){
  return String(s||'')
    .replace(/`+/g, '')
    .replace(/(^|[\\s(])\\*\\*(?=\\S)([^*\\n]*?\\S)\\*\\*(?=[\\s).,;:!?]|$)/gm, '$1$2')
    .replace(/(^|[\\s(])\\*(?=[A-Za-z])([^*\\n]*?[A-Za-z0-9])\\*(?=[\\s).,;:!?]|$)/gm, '$1$2');
}
function collectEmails(){ return window.R2_SUB.emails || {}; }
function currentText(letter){ var ta=document.getElementById('ta-'+letter); return ta?ta.value:''; }
function emailKey(letter){
  return 'r2-email-'+window.R2_SUB.id+'-'+letter+'-'+collectEmails()[letter].revision;
}
function issueBoxes(letter){
  return Array.from(document.querySelectorAll('input[data-letter="'+letter+'"]'));
}
function saveEmail(letter){
  var boxes=issueBoxes(letter);
  var draft={text:currentText(letter), selected:boxes.map(function(b){return b.checked;})};
  try{ localStorage.setItem(emailKey(letter), JSON.stringify(draft)); }catch(e){}
}
function restoreEmail(letter){
  try{
    var draft=JSON.parse(localStorage.getItem(emailKey(letter)));
    var boxes=issueBoxes(letter);
    if(!draft || typeof draft.text!=='string' || draft.selected.length!==boxes.length) return;
    var ta=document.getElementById('ta-'+letter);
    ta.value=draft.text; ta.dataset.restored='1';
    boxes.forEach(function(b,i){ b.checked=draft.selected[i]; });
  }catch(e){}
}
function selectedEmail(letter){
  var em=collectEmails()[letter], parts=[em.intro], number=0;
  issueBoxes(letter).forEach(function(b){
    if(b.checked) parts.push(em.issues[Number(b.dataset.idx)].text.replace(/^\\d+\\./, (++number)+'.'));
  });
  parts.push(em.outro);
  return parts.filter(function(p){return p&&p.trim();}).join('\\n\\n');
}
function rebuild(letter,box){
  var ta=document.getElementById('ta-'+letter);
  if(ta.value!==ta.dataset.generated &&
     !window.confirm('Changing the selection will replace your manual edits with the template text. Continue?')){
    box.checked=!box.checked;
    return;
  }
  ta.value=ta.dataset.generated=selectedEmail(letter);
  saveEmail(letter);
}
function copyEmail(letter){
  var t=cleanPlainEmail(currentText(letter));
  var ta=document.getElementById('ta-'+letter);
  if(ta && ta.value!==t){ ta.value=t; saveEmail(letter); }
  if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(t); }
  else if(ta){ ta.select(); document.execCommand('copy'); }
}
function downloadEmail(letter){
  var t=cleanPlainEmail(currentText(letter)); var blob=new Blob([t],{type:'text/plain;charset=utf-8'});
  var a=document.createElement('a'); a.href=URL.createObjectURL(blob);
  a.download='email-option-'+letter.toLowerCase()+'.txt'; a.click();
}
function initTocSpy(){
  var nav=document.querySelector('nav.toc'); if(!nav) return;
  var links=Array.prototype.slice.call(nav.querySelectorAll('a[href^="#"]'));
  var pairs=[];
  links.forEach(function(a){
    var id=a.getAttribute('href').slice(1);
    var el=id?document.getElementById(id):null;
    if(el){ pairs.push({a:a,el:el}); }
  });
  if(!pairs.length) return;
  var current=null;
  function setActive(a){
    if(current===a) return;
    pairs.forEach(function(p){
      var isAct=(p.a===a);
      p.a.classList.toggle('active', isAct);
      if(isAct){ p.a.setAttribute('aria-current','location'); }
      else { p.a.removeAttribute('aria-current'); }
    });
    current=a;
  }
  var ticking=false;
  function update(){
    ticking=false;
    var threshold=160;
    var active=pairs[0].a;
    for(var i=0;i<pairs.length;i++){
      if(pairs[i].el.getBoundingClientRect().top<=threshold){ active=pairs[i].a; }
    }
    var atBottom=(window.innerHeight+window.scrollY)>=(document.documentElement.scrollHeight-4);
    var lastTop=pairs[pairs.length-1].el.getBoundingClientRect().top;
    if(atBottom && lastTop<window.innerHeight*0.85){ active=pairs[pairs.length-1].a; }
    setActive(active);
  }
  function onScroll(){ if(!ticking){ ticking=true; window.requestAnimationFrame(update); } }
  window.addEventListener('scroll', onScroll, {passive:true});
  window.addEventListener('resize', onScroll, {passive:true});
  window.addEventListener('hashchange', update);
  links.forEach(function(a){ a.addEventListener('click', function(){ setActive(a); }); });
  update();
}
function initEmails(){
  Object.keys(collectEmails()).forEach(function(letter){
    restoreEmail(letter);
    var ta=document.getElementById('ta-'+letter);
    if(ta){
      ta.dataset.generated=ta.dataset.restored ? selectedEmail(letter) : ta.value;
      ta.addEventListener('input', function(){ saveEmail(letter); });
    }
    var boxes=Array.prototype.slice.call(document.querySelectorAll('input[data-letter="'+letter+'"]'));
    boxes.forEach(function(b){ b.addEventListener('change', function(){ rebuild(letter,b); }); });
  });
}
document.addEventListener('DOMContentLoaded', function(){ initEmails(); initTocSpy(); });
"""

JS_SORT = """
(function(){
  var table = document.querySelector('table.sortable');
  if(!table) return;
  var tbody = table.tBodies[0];
  var curKey = null, curDir = -1;
  function rows(){ return Array.prototype.slice.call(tbody.rows); }
  function sortBy(key, dir){
    var th = table.querySelector('th[data-key="'+key+'"]');
    var type = th ? th.getAttribute('data-type') : 'text';
    rows().sort(function(a,b){
      var av = a.getAttribute('data-'+key)||'';
      var bv = b.getAttribute('data-'+key)||'';
      if(type==='num'){ return (Number(av)-Number(bv))*dir; }
      return String(av).localeCompare(String(bv))*dir;
    }).forEach(function(r){ tbody.appendChild(r); });
    var hs = table.querySelectorAll('th.sortable');
    for(var i=0;i<hs.length;i++){ hs[i].classList.remove('asc','desc'); }
    if(th){ th.classList.add(dir<0?'desc':'asc'); }
    curKey = key; curDir = dir;
  }
  sortBy('id', -1);
  var hs = table.querySelectorAll('th.sortable');
  for(var i=0;i<hs.length;i++){
    (function(th){
      th.addEventListener('click', function(){
        var key = th.getAttribute('data-key');
        var dir = (key === curKey) ? -curDir : 1;
        sortBy(key, dir);
      });
    })(hs[i]);
  }
})();
"""


WIP_RIBBON_HTML = (
    '<div class="wip-ribbon-wrap" aria-label="Work in progress">'
    '<div class="wip-ribbon">Work in progress</div>'
    '</div>'
)

INDEX_CHECK_BADGES = [
    ("metacheck", "MetaCheck", "https://www.scienceverse.org/metacheck/", "MetaCheck (ScienceVerse)"),
    ("chetameck", "ChetaMeck", "https://github.com/replicationresearch/manuscriptchecker", "ChetaMeck (R2 manuscriptchecker)"),
    ("plagcheck", "PlagCheck", "https://github.com/replicationresearch/manuscriptchecker", "PlagCheck (R2 manuscriptchecker)"),
    ("regcheck", "RegCheck", "https://regcheck.app/", "RegCheck.app (preregistration comparison)"),
    ("reprocrowd", "ReproCrowd", "https://github.com/forrtproject/reprocrowd-app", "ReproCrowd (computational reproducibility)"),
]


def render_index_check_badges(asset_prefix: str = "") -> str:
    links = []
    for key, label, href, title in INDEX_CHECK_BADGES:
        src = f"{asset_prefix}assets/checks/{key}.png"
        links.append(
            f'<a class="chk-badge" href="{html.escape(href)}" target="_blank" rel="noopener" '
            f'title="{html.escape(title)}">'
            f'<img src="{html.escape(src)}" alt="{html.escape(label)} logo">'
            f'<span>{html.escape(label)}</span></a>'
        )
    return '<nav class="r2-check-badges" aria-label="Check tools">' + "".join(links) + '</nav>'


def render_submission_check_badges(reports, asset_prefix: str = "../") -> str:
    by_engine = {}
    for rel, lbl in reports:
        eng = check_icons.engine_for_filename(rel)
        if eng:
            # Prefer server report over local/ref_consistency for MetaCheck
            if eng not in by_engine or (eng == "metacheck" and rel.endswith("metacheck_server_report.html")):
                by_engine[eng] = (rel, lbl)
        elif "reproai_report" in rel.lower():
            by_engine.setdefault("reproai", (rel, lbl))
    order = [
        ("metacheck", "MetaCheck"),
        ("chetameck", "ChetaMeck"),
        ("plagcheck", "PlagCheck"),
        ("regcheck", "RegCheck"),
        ("reprocrowd", "ReproCrowd"),
        ("reproai", "ReproAI"),
    ]
    links = []
    for key, short_label in order:
        if key not in by_engine:
            continue
        rel, full_lbl = by_engine[key]
        href = url_enc(rel)
        if key in check_icons.CHECK_ALTS:
            src = f"{asset_prefix}assets/checks/{key}.png"
            media = f'<img src="{html.escape(src)}" alt="{html.escape(short_label)} logo">'
        else:
            media = '<span class="chk-badge-mono" aria-hidden="true">AI</span>'
        links.append(
            f'<a class="chk-badge" href="{href}" target="_blank" rel="noopener" '
            f'title="Open {html.escape(full_lbl)}">'
            f'{media}<span>{html.escape(short_label)}</span></a>'
        )
    if not links:
        return ""
    return '<nav class="r2-check-badges" aria-label="Jump directly to check reports">' + "".join(links) + '</nav>'


def render_about(submissions, out_dir: Path, base: str, logo: str):
    """Landing page (index.html): About the initial checks, how it works,
    non-finality disclaimer, and sources with citations."""
    n_sub = len(submissions)
    n_pub = sum(1 for s in submissions if (s.get("sheet_status") or {}).get("bucket") == "published")
    pub_note = f" ({n_pub} already published)" if n_pub else ""

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Initial Editorial Checks | Replication Research (R2)</title>
<link rel="icon" type="image/png" href="favicon.png?v=green">
<style>{site_css("")}</style></head><body>
{render_navbar(root_rel="", active="about")}

<section class="hero">
  <div class="wrap hero-inner">
    <div class="hero-main">
      <p class="hero-kicker">Replication Research (R2): Desk-stage screening</p>
      <h1>Initial editorial checks</h1>
      <p class="hero-lead">Before open peer review, every submission to <em>Replication Research</em> (R2) goes through a standardized initial check using automated screening tools, computational reproducibility checks, and a 25-item checklist.</p>
    </div>
    {render_index_check_badges(asset_prefix="")}
  </div>
</section>

<main id="main" class="wrap">
  {ai_disclaimer.disclaimer_html()}

  <h2 id="what-it-is">What is the Initial Check?</h2>
  <p>The initial check screens submissions for transparency, statistical reporting, and computational reproducibility issues before peer review. This site currently lists <strong>{n_sub}</strong> active or published submissions{html.escape(pub_note)}.</p>
  <div class="card-grid">
    <div class="card">
      <h3>Not a final decision</h3>
      <p>Automated and AI-assisted reports are not editorial decisions. Human editors read every manuscript independently, verify flagged points, and decide what to ask authors to revise before peer review.</p>
    </div>
    <div class="card">
      <h3>Documented scope</h3>
      <p>Each report lists both what was checked and what was <strong>not</strong> checked (for example, restricted data not processed with AI, commercial plagiarism databases, or manual PubPeer author searches).</p>
    </div>
    <div class="card">
      <h3>Privacy and status updates</h3>
      <p>Results of declined and withdrawn submissions are not published. Cover letters, reviewer email addresses, and unpublished raw data are never published.</p>
    </div>
  </div>

  <h2 id="how-it-works">How does the Initial Check work?</h2>
  <p>Each submission is checked against the 25-item <em>Initial Editorial Assessment Form</em> (based on TOP 2025 and R2&#39;s open peer review guidelines) using the tools below. Submissions that passed the desk stage before this pipeline existed are labeled as <em>Retrospective checks</em>.</p>

  <div class="card-grid">
    <div class="card">
      <div class="engine-head">
        <img src="assets/checks/metacheck.png" alt="MetaCheck logo">
        <div><h3><a href="https://www.scienceverse.org/metacheck/" target="_blank" rel="noopener">MetaCheck &#8599;</a></h3><span class="engine-sub">ScienceVerse R package and hosted server</span></div>
      </div>
      <p>Checks statistical reporting consistency (<code>statcheck</code>), exact 3-decimal <em>p</em>-values, non-significant and marginal-significance wording, power analyses, and disclosure statements.</p>
    </div>
    <div class="card">
      <div class="engine-head">
        <img src="assets/checks/chetameck.png" alt="ChetaMeck logo">
        <div><h3><a href="https://github.com/replicationresearch/manuscriptchecker" target="_blank" rel="noopener">ChetaMeck &#8599;</a></h3><span class="engine-sub">GROBID TEI-XML, CrossRef, RetractionWatch, and PubPeer</span></div>
      </div>
      <p>Checks reference consistency, CrossRef metadata, retracted or PubPeer-flagged citations, open-science statements, and URL validity.</p>
    </div>
    <div class="card">
      <div class="engine-head">
        <img src="assets/checks/plagcheck.png" alt="PlagCheck logo">
        <div><h3><a href="https://github.com/replicationresearch/manuscriptchecker" target="_blank" rel="noopener">PlagCheck &#8599;</a></h3><span class="engine-sub">Open-corpus similarity check (Europe PMC and OpenAlex)</span></div>
      </div>
      <p>Screens manuscripts against open full texts using phrase and shingle matching, without proprietary plagiarism databases.</p>
    </div>
    <div class="card">
      <div class="engine-head">
        <img src="assets/checks/regcheck.png" alt="RegCheck logo">
        <div><h3><a href="https://regcheck.app/" target="_blank" rel="noopener">RegCheck.app &#8599;</a></h3><span class="engine-sub">Automated preregistration comparison (API v1)</span></div>
      </div>
      <p>Detects OSF registrations, AsPredicted PDFs, and protocol files, then compares preregistered hypotheses, exclusions, and analyses against the manuscript.</p>
    </div>
    <div class="card">
      <div class="engine-head">
        <img src="assets/checks/reprocrowd.png" alt="ReproCrowd logo">
        <div><h3><a href="https://github.com/forrtproject/reprocrowd-app" target="_blank" rel="noopener">ReproCrowd &#8599;</a></h3><span class="engine-sub">FORRT computational reproduction workflow</span></div>
      </div>
      <p>Three checks: <strong>Computational</strong> runs the authors&#39; own code and compares every selected reported result; <strong>Descriptive</strong> compares the described methods with the scripts (an advisory model assessment); <strong>Recreation</strong> rebuilds the analysis from the methods and data, first blind, then with documented revisions. Verdicts are labelled &ldquo;Judged by AI&rdquo; unless a person reviewed them.</p>
    </div>
    <div class="card">
      <div class="engine-head">
        <span class="chk-badge-mono" aria-hidden="true">AI</span>
        <div><h3><a href="https://github.com/replicationresearch/initialcheck/blob/main/REPRO_STANDARDS.md" target="_blank" rel="noopener">ReproAI &#8599;</a></h3><span class="engine-sub">Earlier submissions</span></div>
      </div>
      <p>The agent-run reproducibility check used for earlier submissions: authors&#39; code and independent R/Python reimplementations, with the verification scripts published with each report.</p>
    </div>
  </div>

  <h3 id="status-labels">Checklist status labels</h3>
  {STATUS_LEGEND_HTML}
  <p>Each check ends with a color-coded desk-stage signal (<em>Clearly within scope for review</em>; <em>Within scope: minor revision before review</em>; <em>Within scope: send back for data and code</em>; or <em>Borderline scope or transparency</em>) alongside the submission&#39;s <a href="overview.html">current editorial status</a>.</p>

  <h2 id="sources">Sources and citations</h2>
  <p>If you use or refer to the R2 initial check procedure, checklist, or pipeline, please cite the relevant sources below:</p>
  <ul class="cite-list">
    <li><strong>Initial Editorial Assessment Form and Pipeline (v2.0):</strong> M&uuml;ller, M., R&ouml;seler, L., &amp; Wallrich, L. (2026). <em>Initial Editorial Assessment Form and Automated Screening Pipeline (Replication Research)</em> (Version 2.0). Zenodo: <a href="https://doi.org/10.5281/zenodo.17911972" target="_blank" rel="noopener">https://doi.org/10.5281/zenodo.17911972</a>. Procedure record: <a href="https://zenodo.org/records/18229852" target="_blank" rel="noopener">https://zenodo.org/records/18229852</a>. Source code: <a href="https://github.com/replicationresearch/initialcheck" target="_blank" rel="noopener">github.com/replicationresearch/initialcheck</a>.</li>
    <li><strong>Replication Research (R2) Journal Description:</strong> R&ouml;seler, L., et al. (2025). <em>Replication Research</em>. Zenodo: <a href="https://doi.org/10.5281/zenodo.17241396" target="_blank" rel="noopener">https://doi.org/10.5281/zenodo.17241396</a>. Journal website: <a href="https://www.replicationresearch.org/" target="_blank" rel="noopener">https://www.replicationresearch.org/</a>.</li>
    <li><strong>TOP 2025 Guidelines:</strong> Grant, S., Mayo-Wilson, E., Kianersi, S., Naaman, K., &amp; Henschel, B. (2025). <em>Transparency and Openness Promotion (TOP) Guidelines 2025</em>. MetaArXiv: <a href="https://doi.org/10.31222/osf.io/nmfs6_v2" target="_blank" rel="noopener">https://doi.org/10.31222/osf.io/nmfs6_v2</a>.</li>
    <li><strong>MetaCheck:</strong> Lakens, D., DeBruine, L., Bekkers, R., et al. <em>MetaCheck: Automated checks for scientific manuscripts</em> (ScienceVerse): <a href="https://doi.org/10.59350/x5h3c-54450" target="_blank" rel="noopener">https://doi.org/10.59350/x5h3c-54450</a>, <a href="https://www.scienceverse.org/metacheck/" target="_blank" rel="noopener">scienceverse.org/metacheck</a>, <a href="https://github.com/scienceverse/metacheck" target="_blank" rel="noopener">github.com/scienceverse/metacheck</a>.</li>
    <li><strong>ChetaMeck and PlagCheck:</strong> Replication Research <em>manuscriptchecker</em> (Python pipeline using GROBID TEI-XML, CrossRef, RetractionWatch, PubPeer, Europe PMC, and OpenAlex): <a href="https://github.com/replicationresearch/manuscriptchecker" target="_blank" rel="noopener">github.com/replicationresearch/manuscriptchecker</a>.</li>
    <li><strong>RegCheck.app:</strong> Cummins, J., et al. <em>RegCheck: Automated preregistration-to-manuscript comparison</em>: <a href="https://regcheck.app/" target="_blank" rel="noopener">https://regcheck.app/</a>, <a href="https://github.com/JamieCummins/regcheck" target="_blank" rel="noopener">github.com/JamieCummins/regcheck</a>.</li>
    <li><strong>ReproCrowd:</strong> FORRT <em>ReproCrowd</em> computational reproduction workflow (Computational, Descriptive and Recreation checks): <a href="https://github.com/forrtproject/reprocrowd-app" target="_blank" rel="noopener">github.com/forrtproject/reprocrowd-app</a>.</li>
    <li><strong>R2 Synthetic Data Generator:</strong> Local browser tool and R <code>synthpop</code> generator for submissions where consent restricts sharing raw data: <a href="https://www.replicationresearch.org/synth/" target="_blank" rel="noopener">replicationresearch.org/synth</a>, <a href="https://github.com/replicationresearch/synth" target="_blank" rel="noopener">github.com/replicationresearch/synth</a>.</li>
  </ul>
</main>

{render_footer(root_rel="")}
</body></html>"""
    (out_dir / "index.html").write_text(page, encoding="utf-8")


def render_overview(submissions, out_dir: Path, base: str, logo: str):
    """Overview page (overview.html): sortable list of all active/published
    checked submissions with desk-stage signal and synced current status."""
    rows = []
    prefix = html.escape(base.rstrip("/") + "/") if base else ""
    for s in sorted(submissions, key=lambda s: int(str(s["id"])), reverse=True):
        sid = html.escape(str(s["id"]))
        title_text = str(s.get("title", ""))
        title = html.escape(title_text)
        if s.get("doi"):
            title = (f'<a href="https://doi.org/{html.escape(str(s["doi"]))}" '
                     f'target="_blank" rel="noopener">{title}</a>')
        label, color, note = signal_info(s.get("signal", ""))
        sig = signal_cell(label, color, note)
        date_str = html.escape(str(s.get("date", "")))
        vers = s.get("versions") or []
        if len(vers) > 1:
            latest_href = prefix + html.escape(vers[-1]["site_rel"])
            vlinks = ", ".join(
                f'<a href="{prefix}{html.escape(v["site_rel"])}">{html.escape(v["key"])}</a>'
                for v in vers
            )
            sub_cell = f'<a href="{latest_href}">{sid}</a><span class="signal-note">Versions: {vlinks}</span>'
            prev_dates = ", ".join(f'{v["key"]}: {v["date"]}' for v in vers[:-1])
            date_cell = f'{date_str} ({html.escape(vers[-1]["key"])})<span class="signal-note">{html.escape(prev_dates)}</span>'
        else:
            sub_cell = f'<a href="{prefix}{sid}/">{sid}</a>'
            date_cell = date_str
        if s.get("retrospective"):
            date_cell += ('<span class="signal-note" title="Run after the desk stage with the current pipeline and model setup; '
                          'not part of the desk assessment">Retrospective check</span>')
        cur_html, cur_sort = current_status_cell(s.get("sheet_status"))
        rows.append(
            f'<tr data-id="{int(str(s["id"]))}" data-title="{html.escape(title_text)}" '
            f'data-date="{date_str}" data-signal="{html.escape(label)}" '
            f'data-curstatus="{html.escape(cur_sort)}">'
            f'<td>{sub_cell}</td>'
            f'<td class="title-cell">{title}</td>'
            f'<td>{date_cell}</td>'
            f'<td>{sig}</td>'
            f'<td>{cur_html}</td></tr>')

    if rows:
        table = ('<div class="table-wrap"><table class="sortable"><thead><tr>'
                 '<th class="sortable" data-key="id" data-type="num">Submission <span class="arrow"></span></th>'
                 '<th class="sortable" data-key="title" data-type="text">Title <span class="arrow"></span></th>'
                 '<th class="sortable" data-key="date" data-type="text">Checked <span class="arrow"></span></th>'
                 '<th class="sortable" data-key="signal" data-type="text">Desk-stage signal <span class="arrow"></span></th>'
                 '<th class="sortable" data-key="curstatus" data-type="text">Current status <span class="arrow"></span></th>'
                 '</tr></thead>'
                 f'<tbody>{"".join(rows)}</tbody></table></div>')
    else:
        table = '<p class="note">No checked submissions yet. Run a check and push <code>results/&lt;submission-id&gt;/</code>.</p>'

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Overview: Checked Submissions | R2 Initial Editorial Checks</title>
<link rel="icon" type="image/png" href="favicon.png?v=green">
<style>{site_css("")}</style></head><body>
{render_navbar(root_rel="", active="overview")}

<main id="main" class="wrap">
  <header class="r2-header">
    <div class="r2-header-main">
      <div class="r2-brand">
        <p class="r2-kicker"><a href="index.html">&larr; About the initial checks</a></p>
        <h1>Checked submissions</h1>
        <p class="r2-id">Showing <strong>{len(submissions)}</strong> active and published submissions. Declined and withdrawn submissions are not listed.</p>
      </div>
    </div>
    {render_index_check_badges(asset_prefix="")}
  </header>

  {ai_disclaimer.disclaimer_html()}

  <p class="r2-description">Select a submission ID to open its full check, email templates, and verification scripts, or click a column header to sort. See <a href="index.html#sources">About the initial checks</a> for methodology and citations, or view the <a href="TEMPLATE_Initial_Check_Report.html">checklist template (v2.0)</a>.</p>

  {table}
</main>

{render_footer(root_rel="")}
<script>{JS_SORT}</script>
</body></html>"""
    (out_dir / "overview.html").write_text(page, encoding="utf-8")


def render_howto(out_dir: Path):
    """How-to page (how-to.html): interactive decision tree so authors pick one
    workflow at the top and see only the steps for that option."""
    starter_prompt = (
        "This is my own check before submission. Keep all output on this computer: do not commit, push, or publish anything. "
        "Conduct the Replication Research (R2) initial editorial pre-submission check on my "
        "manuscript at <path/to/manuscript.pdf> and data/code at <path/to/data-and-code>. "
        "Follow the screening steps in CHECK_RUNBOOK.md. Keep all outputs local. Do not commit, push or publish. "
        "Run _tools/run_checks.py (MetaCheck, ChetaMeck, PlagCheck, and RegCheck.app if configured), "
        "run the ReproCrowd checks (CHECK_RUNBOOK.md Step 3) and import them with _tools/import_reprocrowd.py, check R2 open-peer-review "
        "unmasking, 3-decimal p-values/df/95% CIs, substantive Social Impact & Responsibility, and "
        "label everything not checked. Write the report under submission_tmp/precheck/."
    )
    js_howto = """
function copyStarterPrompt(){
  var el=document.getElementById('starter-prompt');
  var btn=document.getElementById('copy-prompt-btn');
  if(!el) return;
  var txt=el.textContent||'';
  if(navigator.clipboard && navigator.clipboard.writeText){
    navigator.clipboard.writeText(txt).then(function(){
      if(btn){btn.textContent='Copied!';setTimeout(function(){btn.textContent='Copy prompt';},1800);}
    });
  } else {
    var ta=document.createElement('textarea'); ta.value=txt;
    document.body.appendChild(ta); ta.select(); document.execCommand('copy'); document.body.removeChild(ta);
  }
}
(function(){
  var step1Btns=Array.prototype.slice.call(document.querySelectorAll('[data-step1]'));
  var step2Box=document.getElementById('dtree-step2');
  var step2Btns=Array.prototype.slice.call(document.querySelectorAll('[data-step2]'));
  var panels=Array.prototype.slice.call(document.querySelectorAll('.dtree-panel'));
  var hint=document.getElementById('dtree-hint');
  var resetBtn=document.getElementById('dtree-reset');
  var state={s1:null,s2:null};

  function setPressed(btns, attr, val){
    btns.forEach(function(b){
      var on=(b.getAttribute(attr)===val);
      b.classList.toggle('active', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function render(updateHash){
    setPressed(step1Btns, 'data-step1', state.s1);
    setPressed(step2Btns, 'data-step2', state.s2);
    var activePanel=null;
    if(state.s1==='browser'){
      if(step2Box) step2Box.hidden=true;
      activePanel='browser';
    } else if(state.s1==='local'){
      if(step2Box) step2Box.hidden=false;
      if(state.s2==='cli') activePanel='local-cli';
      else if(state.s2==='agent') activePanel='local-agent';
    } else {
      if(step2Box) step2Box.hidden=true;
    }
    panels.forEach(function(p){ p.hidden=(p.id!=='panel-'+activePanel); });
    if(hint){
      if(!state.s1){
        hint.textContent='Select an option above to display the matching instructions.';
        hint.hidden=false;
      } else if(state.s1==='local' && !state.s2){
        hint.textContent='Select whether you want to run the commands manually or with a coding agent.';
        hint.hidden=false;
      } else {
        hint.hidden=true;
      }
    }
    if(resetBtn) resetBtn.hidden=(!state.s1);
    if(updateHash){
      if(activePanel){ history.replaceState(null, '', '#'+activePanel); }
      else if(window.location.hash){ history.replaceState(null, '', window.location.pathname + window.location.search); }
    }
  }

  step1Btns.forEach(function(b){
    b.addEventListener('click', function(){
      var v=b.getAttribute('data-step1');
      if(state.s1!==v){ state.s1=v; if(v!=='local') state.s2=null; }
      render(true);
    });
  });
  step2Btns.forEach(function(b){
    b.addEventListener('click', function(){
      state.s1='local';
      state.s2=b.getAttribute('data-step2');
      render(true);
    });
  });
  if(resetBtn){
    resetBtn.addEventListener('click', function(){
      state.s1=null; state.s2=null;
      render(true);
    });
  }

  function applyHash(){
    var h=(window.location.hash||'').replace(/^#/,'');
    if(h==='browser'){ state.s1='browser'; state.s2=null; }
    else if(h==='local-cli'){ state.s1='local'; state.s2='cli'; }
    else if(h==='local-agent'){ state.s1='local'; state.s2='agent'; }
    render(false);
  }
  window.addEventListener('hashchange', applyHash);
  applyHash();
})();
"""

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>How to Run the Initial Check | Replication Research (R2)</title>
<link rel="icon" type="image/png" href="favicon.png?v=green">
<style>{site_css("")}</style></head><body>
{render_navbar(root_rel="", active="howto")}

<main id="main" class="wrap">
  <header class="r2-header">
    <div class="r2-header-main">
      <div class="r2-brand">
        <p class="r2-kicker"><a href="index.html">&larr; About the initial checks</a></p>
        <h1>How to run the initial check before submission</h1>
        <p class="r2-id">Choose your preferred workflow below to see only the steps that apply to you.</p>
      </div>
    </div>
    {render_index_check_badges(asset_prefix="")}
  </header>

  <div class="callout warn">
    <h3>Privacy and data use</h3>
    <p>Do not upload confidential participant data, restricted secondary datasets (such as registration-gated surveys), or datasets whose license forbids AI processing to third-party web services or cloud AI models. Run checks locally or use a synthetic dataset (<a href="https://www.replicationresearch.org/synth/" target="_blank" rel="noopener">R2 Synthetic Data Generator</a>) when raw data cannot be shared.</p>
  </div>

  <section class="dtree" aria-label="Choose your pre-submission check workflow">
    <div class="dtree-head">
      <p class="dtree-q">1. Where do you want to run the check?</p>
      <button id="dtree-reset" class="dtree-reset" type="button" hidden>Reset choice</button>
    </div>
    <div class="dtree-options">
      <button class="dtree-choice" type="button" data-step1="browser" aria-pressed="false">
        <strong>In the browser (~10 min, no installation)</strong>
        <span>Quick manual self-check using MetaCheck, RegCheck.app, the R2 Synthetic Data Generator, and the 25-item checklist.</span>
      </button>
      <button class="dtree-choice" type="button" data-step1="local" aria-pressed="false">
        <strong>Locally on my computer (Python &amp; R)</strong>
        <span>Run the full R2 screening pipeline on a local copy of your manuscript, data, and analysis code.</span>
      </button>
    </div>

    <div id="dtree-step2" class="dtree-sub" hidden>
      <div class="dtree-head">
        <p class="dtree-q">2. How do you want to run the local pipeline?</p>
      </div>
      <div class="dtree-options">
        <button class="dtree-choice" type="button" data-step2="cli" aria-pressed="false">
          <strong>Command line only</strong>
          <span>Run MetaCheck, ChetaMeck, PlagCheck, RegCheck.app, and HTML reports yourself in the terminal.</span>
        </button>
        <button class="dtree-choice" type="button" data-step2="agent" aria-pressed="false">
          <strong>With a coding agent (full checklist + ReproCrowd)</strong>
          <span>Use Claude Code, Codex, OpenCode, or Antigravity to run the screening tools, verify your code from raw data, and fill the 25-item checklist.</span>
        </button>
      </div>
    </div>

    <p id="dtree-hint" class="dtree-hint">Select an option above to display the matching instructions.</p>
  </section>

  <section id="panel-browser" class="dtree-panel" hidden>
    <div class="dtree-panel-head">
      <h2>Browser check</h2>
      <span class="dtree-badge">~10 minutes, no installation</span>
    </div>
    <ol class="step-list">
      <li>
        <h3>Unmask your manuscript and complete R2 declarations</h3>
        <p>R2 uses <strong>open peer review</strong>, not anonymous review. Include author names, affiliations, ORCIDs, ethics/IRB approval and informed consent details, funding, conflicts of interest, CRediT roles, AI-use disclosure, a 21-word transparency statement (sample-size determination, exclusions, manipulations, and measures), and a substantive <em>Social Impact &amp; Responsibility</em> section in the main manuscript.</p>
      </li>
      <li>
        <h3>Check statistical reporting and references with MetaCheck</h3>
        <p>Upload your manuscript PDF to <a href="https://www.scienceverse.org/metacheck/" target="_blank" rel="noopener">MetaCheck &#8599;</a> to check for statistical inconsistencies (<code>statcheck</code>), imprecise <em>p</em>-values, and missing disclosures. Report <em>p</em>-values to 3 decimal places (<code>p &lt; .001</code> below <code>.001</code>), degrees of freedom (<code>df</code>) for correlations and test statistics, 95% confidence intervals for central effects, and formal contrast tests for comparative claims.</p>
      </li>
      <li>
        <h3>Compare against your preregistration with RegCheck.app</h3>
        <p>If your study was preregistered, run a private comparison on <a href="https://regcheck.app/" target="_blank" rel="noopener">RegCheck.app &#8599;</a> and report any deviations (hypotheses, exclusions, sample size, or analyses) in a dedicated section of the manuscript.</p>
      </li>
      <li>
        <h3>Verify data, runnable code, and privacy</h3>
        <p>Deposit your de-identified dataset, a tested plain-text analysis script (<code>.R</code>, <code>.py</code>, <code>.sps</code>, or <code>.do</code> using relative paths, not local machine paths), and a variable codebook on OSF or Zenodo under an open license (e.g., CC BY 4.0 or MIT). Re-run the script in a clean session. If consent terms prevent sharing raw data, generate a local synthetic dataset in your browser with the <a href="https://www.replicationresearch.org/synth/" target="_blank" rel="noopener">R2 Synthetic Data Generator &#8599;</a> so reviewers can test your code.</p>
      </li>
      <li>
        <h3>Check the 25-item R2 checklist</h3>
        <p>Compare your submission against the <a href="TEMPLATE_Initial_Check_Report.html">checklist template (v2.0)</a> or the downloadable Word/PDF form on Zenodo (<a href="https://doi.org/10.5281/zenodo.17911972" target="_blank" rel="noopener">10.5281/zenodo.17911972</a>).</p>
      </li>
    </ol>
  </section>

  <section id="panel-local-cli" class="dtree-panel" hidden>
    <div class="dtree-panel-head">
      <h2>Local pipeline (command line only)</h2>
      <span class="dtree-badge">Python &amp; R</span>
    </div>
    <ol class="step-list">
      <li>
        <h3>Clone the repository and configure paths</h3>
        <p>Clone <a href="https://github.com/replicationresearch/initialcheck" target="_blank" rel="noopener">replicationresearch/initialcheck</a> (and the companion <a href="https://github.com/replicationresearch/manuscriptchecker" target="_blank" rel="noopener">manuscriptchecker</a> environment) and copy the config template:</p>
        <pre><code>git clone https://github.com/replicationresearch/initialcheck.git
cd initialcheck
cp config.example.json config.json</code></pre>
        <p>Set <code>metacheck_dir</code> (and your local Python / R paths) in <code>config.json</code>. For automatic preregistration comparison, generate an API key at <a href="https://regcheck.app/login" target="_blank" rel="noopener">regcheck.app/login</a> (Profile &rarr; <code>rc_live_...</code>) and add it to git-ignored <code>config.json</code> as <code>&quot;regcheck_api_key&quot;</code> (or set <code>REGCHECK_API_KEY</code>).</p>
      </li>
      <li>
        <h3>Run the automated screening tools</h3>
        <p>Run MetaCheck (hosted server), ChetaMeck (GROBID, CrossRef, RetractionWatch, and PubPeer), PlagCheck (Europe PMC and OpenAlex), and RegCheck.app on a copy of your manuscript:</p>
        <pre><code>python _tools/run_checks.py path/to/manuscript.pdf submission_tmp/precheck/metacheck_run \
  --metacheck-server https://metacheckserve.metacheck.src.surf-hosted.nl</code></pre>
        <p>HTML reports are written to <code>submission_tmp/precheck/metacheck_run/</code> and <code>submission_tmp/precheck/regcheck/</code>.</p>
      </li>
      <li>
        <h3>Build the HTML summary locally</h3>
        <p>Generate a local tools-only summary. The editorial checklist is unassessed. Annotations need findings and the XML file.</p>
        <pre><code>python _tools/build_outcomes.py --tools-only --out submission_tmp/precheck --title &quot;Your Manuscript Title&quot;</code></pre>
      </li>
    </ol>
  </section>

  <section id="panel-local-agent" class="dtree-panel" hidden>
    <div class="dtree-panel-head">
      <h2>Local pipeline with a coding agent</h2>
      <span class="dtree-badge">Full 25-item checklist + ReproCrowd</span>
    </div>
    <ol class="step-list">
      <li>
        <h3>Clone the repository and configure paths</h3>
        <p>Clone <a href="https://github.com/replicationresearch/initialcheck" target="_blank" rel="noopener">replicationresearch/initialcheck</a> (and the companion <a href="https://github.com/replicationresearch/manuscriptchecker" target="_blank" rel="noopener">manuscriptchecker</a> environment) and copy the config template:</p>
        <pre><code>git clone https://github.com/replicationresearch/initialcheck.git
cd initialcheck
cp config.example.json config.json</code></pre>
        <p>Set <code>metacheck_dir</code> (and your local Python / R paths) in <code>config.json</code>. For automatic preregistration comparison, generate an API key at <a href="https://regcheck.app/login" target="_blank" rel="noopener">regcheck.app/login</a> (Profile &rarr; <code>rc_live_...</code>) and add it to git-ignored <code>config.json</code> as <code>&quot;regcheck_api_key&quot;</code> (or set <code>REGCHECK_API_KEY</code>).</p>
      </li>
      <li>
        <h3>Open the repository in a coding agent and run the starter prompt</h3>
        <p>Open <code>initialcheck</code> in your coding agent (e.g., Claude Code, Codex, OpenCode, or Antigravity) and paste this prompt (adapted from <code>prompt.txt</code>). The agent runs <code>_tools/run_checks.py</code>, runs ReproCrowd on your code and data, checks the 25-item checklist, and writes all reports under <code>submission_tmp/precheck/</code>:</p>
        <div class="prompt-box">
          <div class="copy-bar">
            <span class="note">Starter prompt for local pre-submission check</span>
            <button id="copy-prompt-btn" class="btn btn-sm" type="button" onclick="copyStarterPrompt()">Copy prompt</button>
          </div>
          <pre id="starter-prompt">{html.escape(starter_prompt)}</pre>
        </div>
      </li>
      <li>
        <h3>Inspect the generated reports</h3>
        <p>Open <code>submission_tmp/precheck/OUTCOMES.html</code>, <code>ANNOTATED_manuscript.html</code>, and the ReproCrowd reports under <code>ReproCrowd check/</code> in your browser to review all flagged passages and verification results before submitting.</p>
      </li>
    </ol>
  </section>

  <h2 id="submission-checklist">Before submitting to Replication Research</h2>
  <div class="callout">
    <h3>Four items to check before uploading to OJS</h3>
    <p>1. <strong>Non-commercial preprint DOI</strong> (e.g., OSF Preprints, PsyArXiv, SocArXiv, bioRxiv, Zenodo) linked in the manuscript and cover letter.<br>
    2. <strong>Unmasked manuscript</strong> with author details, IRB/ethics statement, CRediT roles, COI, funding, AI-use disclosure, 21-word statement, and a substantive <em>Social Impact &amp; Responsibility</em> section.<br>
    3. <strong>Persistent repository DOI</strong> (OSF or Zenodo, with an open license) containing de-identified or synthetic data, runnable plain-text code, and a variable codebook.<br>
    4. <strong>Cover letter</strong> listing at least two independent reviewer suggestions, applied-for open-science badges, and the reporting guideline followed (e.g., JARS, STROBE, PRISMA).</p>
  </div>
  <p>Questions or suggestions about this workflow or the automated checks? <a href="{FEEDBACK_FORM_URL}" target="_blank" rel="noopener">Share feedback with the R2 editorial team &#8599;</a> or email <code>contact[at]replicationresearch[dot]org</code>.</p>
</main>

{render_footer(root_rel="")}
<script>{js_howto}</script>
</body></html>"""
    (out_dir / "how-to.html").write_text(page, encoding="utf-8")


def issue_label(text: str) -> str:
    first = text.splitlines()[0] if text else ""
    first = re.sub(r"^\s*\d+\.\s*", "", first)
    m = re.search(r"\.\s", first)
    if m and m.start() > 5:
        first = first[: m.start() + 1]
    if len(first) > 70:
        first = first[:70].rstrip() + "…"
    return first


def render_email_block(letter, opt):
    parsed = split_issues(opt["body"])
    issues = parsed["issues"]
    labels = []
    for i, iss in enumerate(issues):
        short = issue_label(iss["text"])
        labels.append(
            f'<label><input type="checkbox" data-letter="{letter}" data-idx="{i}" checked> '
            f'<span>{html.escape(short)}</span></label>')
    body_attr = html.escape(opt["body"])
    title = html.escape(opt["title"])
    return f"""
<div class="email-block" id="email-opt-{letter}">
  <h3>Option {letter} — {title}</h3>
  <p class="email-note">Tick the issues you want to include, edit the text, then copy or download.
     Changes are saved locally only.</p>
  <div class="email-issues">{"".join(labels)}</div>
  <textarea class="email-editor" id="ta-{letter}" spellcheck="false">{body_attr}</textarea>
  <div class="email-actions">
    <button class="btn" type="button" onclick="copyEmail('{letter}')">Copy</button>
    <button class="btn ghost" type="button" onclick="downloadEmail('{letter}')">Download .txt</button>
  </div>
</div>"""


def render_version_bar(versions: list, cur_key: str, root_rel: str) -> str:
    if not versions or len(versions) < 2:
        return ""
    latest_key = versions[-1]["key"]
    pills = []
    for v in versions:
        vnum = v["num"]
        vlbl = v.get("label") or ("Initial submission" if vnum == 1 else "Pre-review revision")
        vdate = v.get("date") or ""
        latest_tag = ", latest" if v["key"] == latest_key else ""
        text = f'Version {vnum}: {vlbl} ({vdate}{latest_tag})'
        if v["key"] == cur_key:
            pills.append(f'<span class="ver-pill active" aria-current="page">{html.escape(text)}</span>')
        else:
            href = root_rel + v["site_rel"]
            pills.append(f'<a class="ver-pill" href="{html.escape(href)}">{html.escape(text)}</a>')
    return (
        '<nav class="r2-versions" aria-label="Check versions">'
        '<span class="r2-versions-label">Check versions:</span>'
        + "".join(pills)
        + "</nav>"
    )


def render_submission(sid, path, base, out_dir, root_rel="../", versions=None, cur_ver="v1", sheet_status=None):
    findings = next((v["findings"] for v in versions or [] if v["key"] == cur_ver), None)
    if findings is None:
        findings = load_checklist(path / "findings.json")
    oc = path / "OUTCOMES.html"
    oc_text = oc.read_text(encoding="utf-8") if oc.exists() else ""
    title = extract_title(oc_text) or str(sid)
    date_str = extract_date(path)
    doi = str(findings.get("doi", "")).strip()
    signal_raw = desk_signal_raw(findings)
    sig_label, sig_color, sig_note = signal_info(signal_raw)
    ver_suffix = f" ({cur_ver})" if (versions and len(versions) > 1) else ""
    storage_id = f"{sid}-{cur_ver}" if (versions and len(versions) > 1 and cur_ver != "v1") else str(sid)

    # Title
    if doi:
        title_html = (f'<h2 class="r2-title"><a href="https://doi.org/{html.escape(doi)}" '
                      f'target="_blank" rel="noopener">{html.escape(title)}</a></h2>')
    else:
        title_html = f'<h2 class="r2-title">{html.escape(title)}</h2>'

    # Findings table
    rows = findings.get("rows", {})
    if isinstance(rows, dict) and rows:
        trs = []
        for name, val in rows.items():
            if not isinstance(val, dict):
                continue
            norm_st = normalize_status(str(val.get("status", "")))
            st = html.escape(norm_st)
            cm = html.escape(str(val.get("comment", "")))
            st_color = status_color(norm_st)
            trs.append(
                f'<tr><td>{html.escape(str(name))}</td>'
                f'<td><span class="status status-{st_color}">{st}</span></td>'
                f'<td>{cm}</td></tr>')
        rows_html = (f'{STATUS_LEGEND_HTML}'
                     f'<table><thead><tr><th>Check</th><th>Status</th>'
                     f'<th>Comment</th></tr></thead>'
                     f'<tbody>{"".join(trs)}</tbody></table>')
    else:
        rows_html = ""

    reports = find_reports(path)

    # Editorial assessment
    ea = path / "Editorial_Assessment.md"
    if ea.exists():
        ea_html = f'<div class="assessment">{md_to_html(ea.read_text(encoding="utf-8"))}</div>'
        if reports:
            # Pages has no directory listings for the report folders.
            ea_html = re.sub(r'href="(?:\./)?(?:metacheck_run|regcheck)/"', 'href="#documents"', ea_html)
        ea_btns = ('<div class="email-actions"><a class="btn" href="Editorial_Assessment.md" '
                   'download>Download .md</a></div>')
    else:
        ea_html, ea_btns = "", ""

    # Emails
    email_file = path / "Email_to_authors.txt"
    email_html = ""
    email_js = ""
    if email_file.exists():
        options = parse_email(email_file.read_text(encoding="utf-8-sig"))
        emails_js = {}
        blocks = []
        for opt in options:
            letter = opt["letter"]
            parsed = split_issues(opt["body"])
            parsed["revision"] = hashlib.sha256(opt["body"].encode()).hexdigest()[:16]
            emails_js[letter] = parsed
            blocks.append(render_email_block(letter, opt))
        email_html = "".join(blocks)
        data = json.dumps({"id": storage_id, "emails": emails_js}).replace("<", r"\u003c")
        email_js = f"<script>window.R2_SUB={data};</script>"

    # Checks summary + outcomes + build provenance + optional RegCheck setup banner
    checks_html = checks_summary_html(path, asset_prefix=root_rel)
    regcheck_banner = regcheck_setup_banner(path)
    outcomes = outcomes_html(findings)
    prov = extract_provenance(oc_text)
    prov_html = ""
    if prov:
        prov_parts = []
        for key in ["Agent", "Model", "Prompter", "Generated"]:
            if prov.get(key):
                prov_parts.append(
                    f'<div><span class="prov-key">{html.escape(key)}</span> {html.escape(prov[key])}</div>')
        prov_html = '<div class="r2-provenance">' + "".join(prov_parts) + "</div>"

    # Documents / reports
    doc_html = document_links(path, reports, asset_prefix=root_rel) if (reports or (path / "manuscript.pdf").exists()) else ""

    # Assemble page sections (in order) for the floating TOC
    sections = []
    if ea_html:
        sections.append({"anchor": "editorial-assessment", "title": "Editorial assessment",
                         "html": f'<h2 id="editorial-assessment">Editorial assessment</h2>{ea_btns}{ea_html}'})
    for o in outcomes:
        sections.append(o)
    if checks_html:
        sections.append({"anchor": "checks-summary", "title": "Checks summary",
                         "html": f'<h2 id="checks-summary">Checks summary</h2>{checks_html}'})
    if rows_html:
        sections.append({"anchor": "findings", "title": "Findings",
                         "html": f'<h2 id="findings">Findings</h2>{rows_html}'})
    if email_html:
        sections.append({"anchor": "emails", "title": "Email templates",
                         "html": f'<h2 id="emails">Email templates</h2>{email_html}'})
    if doc_html:
        sections.append({"anchor": "documents", "title": "Documents & reports",
                         "html": f'<h2 id="documents">Documents &amp; reports</h2>{doc_html}'})

    if sections:
        toc_items = "".join(
            f'<li><a href="#{s["anchor"]}">{html.escape(s["title"])}</a></li>' for s in sections)
        toc_html = f'<nav class="toc" aria-label="Contents"><h4>Contents</h4><ul>{toc_items}</ul></nav>'
    else:
        toc_html = ""
    content = "".join(s["html"] for s in sections)

    version_bar = render_version_bar(versions or [], cur_ver, root_rel)
    if (path / "manuscript.pdf").exists():
        manuscript_btn = '<a class="btn ghost" href="manuscript.pdf" target="_blank">Manuscript</a>'
    elif doi:
        manuscript_btn = (f'<a class="btn ghost" href="https://doi.org/{html.escape(doi)}" target="_blank" '
                          f'rel="noopener" title="Full text not redistributed here (licence)">Manuscript (DOI)</a>')
    else:
        manuscript_btn = ""

    cur_badge_html = ""
    if sheet_status:
        c_html, _ = current_status_cell(sheet_status)
        cur_badge_html = f'<span class="r2-signals-sep">Current status:</span> {c_html}'

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}{html.escape(ver_suffix)} — R2 initial check</title>
<link rel="icon" type="image/png" href="{root_rel}favicon.png?v=green">
<style>{site_css(root_rel)}</style></head><body>
{render_navbar(root_rel=root_rel, active="overview")}
<div class="wrap">
<header class="r2-header">
  <div class="r2-header-main">
    <div class="r2-brand">
      <p class="r2-kicker"><a href="{root_rel}overview.html">&larr; Overview (all checked submissions)</a></p>
      <h1>Initial editorial check</h1>
      <p class="r2-id">Submission <strong>{html.escape(str(sid) + ver_suffix)}</strong>: assessed {html.escape(date_str)}</p>
      {prov_html}
    </div>
  </div>
  {render_submission_check_badges(reports, asset_prefix=root_rel)}
</header>
{ai_disclaimer.disclaimer_html()}
{ai_disclaimer.retrospective_html(ai_disclaimer.retrospective_info(findings))}
{version_bar}
<div class="r2-actions">
  <a class="btn btn-sm" href="findings.json" download>JSON</a>
  {manuscript_btn}
</div>
<div class="layout">
{toc_html}
<main id="main" class="content">
{title_html}
<div class="r2-signals">{signal_badge(sig_label, sig_color)}{cur_badge_html}</div>
{"<p class='signal-note' style='color:var(--muted);margin:.2rem 0 1rem;'>"+html.escape(sig_note)+"</p>" if sig_note else ""}
{regcheck_banner}
{content}
</main>
</div>
</div>
{render_footer(root_rel=root_rel)}
{email_js}
<script>{JS_COMMON}</script>
</body></html>"""
    (out_dir / "index.html").write_text(page, encoding="utf-8")


def iter_submissions(results_dir: Path):
    if not results_dir.exists():
        return
    for p in sorted(results_dir.iterdir()):
        if not p.is_dir() or not re.fullmatch(r"[0-9]+", p.name):
            continue
        if p.is_symlink():
            raise ValueError(f"Expected a submission directory, found a symlink: {p}")
        if (p / "OUTCOMES.html").exists() or (p / "findings.json").exists():
            yield p.name, p


def _ensure_subpage_branding(dest: Path, out_dir: Path, logo: Path, retro: dict | None = None):
    """Ensure every copied submission subpage under _site/<sid>/ uses the
    /initialcheck logo.png and links to /initialcheck/favicon.png."""
    if logo and logo.exists():
        try:
            shutil.copyfile(logo, dest / "logo.png")
        except Exception:
            pass
    for html_file in dest.rglob("*.html"):
        try:
            with html_file.open("rb") as fh:
                head_chunk = fh.read(32768)
            low = head_chunk.lower()
            rel_depth = len(html_file.relative_to(out_dir).parts) - 1
            fav_href = ("../" * rel_depth) + "favicon.png?v=green"
            full_bytes = None
            if not (b'rel="icon"' in low or b"rel='icon'" in low or b'rel="shortcut icon"' in low):
                m = re.search(rb"<head\b[^>]*>", head_chunk, re.IGNORECASE)
                if m:
                    ins_at = m.end()
                    tag = f'\n<link rel="icon" type="image/png" href="{fav_href}">'.encode("utf-8")
                    full_bytes = html_file.read_bytes()
                    full_bytes = full_bytes[:ins_at] + tag + full_bytes[ins_at:]
            else:
                m_fav = re.search(rb'href="(?:\.\./)*favicon\.png(?:\?[^"]*)?"', head_chunk)
                want_attr = f'href="{fav_href}"'.encode("utf-8")
                if m_fav and m_fav.group(0) != want_attr:
                    full_bytes = html_file.read_bytes()
                    full_bytes = full_bytes.replace(m_fav.group(0), want_attr, 1)
            if html_file.name in ("OUTCOMES.html", "ANNOTATED_manuscript.html"):
                if full_bytes is None:
                    full_bytes = html_file.read_bytes()
                if b'src="logo.png"' in full_bytes:
                    full_bytes = full_bytes.replace(b'src="logo.png"', b'src="logo.png?v=green"')
            # AI-generated output disclaimer on every copied report page
            if full_bytes is None:
                full_bytes = html_file.read_bytes()
            full_bytes = ai_disclaimer.inject(full_bytes)
            # runs added only to compare tools say so in their register (comparison_only)
            register = html_file.parent.parent / "risk_register.json"
            comparison = str(read_json(register).get("comparison_only") or "") if register.is_file() else ""
            if (retro or comparison) and html_file.name != "index.html":
                full_bytes = ai_disclaimer.inject_retrospective(full_bytes, retro or {}, comparison)
            if full_bytes is not None:
                html_file.write_bytes(full_bytes)
        except Exception:
            pass


def find_version_dirs(path: Path) -> list:
    """Return sorted [(ver_num, ver_key, ver_path), ...] for v2, v3, ... subdirs."""
    out = []
    for sub in path.iterdir():
        if not sub.is_dir():
            continue
        m = re.match(r"^v(\d+)$", sub.name, re.IGNORECASE)
        if not m:
            continue
        vnum = int(m.group(1))
        if vnum >= 2 and ((sub / "findings.json").exists() or (sub / "OUTCOMES.html").exists()):
            out.append((vnum, f"v{vnum}", sub))
    return sorted(out, key=lambda x: x[0])


def build(results_dir: Path, out_dir: Path, base: str, logo: Path,
          sheet_url: str = SHEET_CSV_URL, fetch_sheet: bool = True, update_cache: bool = False):
    results_dir, out_dir = results_dir.resolve(), out_dir.resolve()
    if not results_dir.is_dir():
        raise ValueError(f"Missing results directory: {results_dir}")
    if results_dir.is_relative_to(out_dir) or out_dir.is_relative_to(results_dir):
        raise ValueError("Results and site output directories must not overlap")
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet_statuses = load_sheet_statuses(
        sheet_url=sheet_url, cache_path=SHEET_CACHE_PATH,
        fetch=fetch_sheet, update_cache=update_cache,
    )
    submissions = []
    skipped = []
    for sid, path in iter_submissions(results_dir):
        sid_key = str(int(sid))
        st_info = sheet_statuses.get(sid_key)
        dest = out_dir / sid
        if st_info and st_info.get("bucket") in ("declined", "withdrawn"):
            if dest.exists():
                shutil.rmtree(dest)
            skipped.append((sid, st_info.get("bucket")))
            print(f"Excluding submission {sid} (sheet status: {st_info.get('bucket')}).")
            continue
        v1_findings = load_checklist(path / "findings.json")
        ver_dirs = find_version_dirs(path)
        versions = [{
            "num": 1,
            "key": "v1",
            "label": str(v1_findings.get("version_label") or "Initial submission"),
            "date": extract_date(path),
            "site_rel": f"{sid}/",
            "path": path,
            "findings": v1_findings,
        }]
        for vnum, vkey, vpath in ver_dirs:
            vf = load_checklist(vpath / "findings.json")
            versions.append({
                "num": vnum,
                "key": vkey,
                "label": str(vf.get("version_label") or "Pre-review revision"),
                "date": extract_date(vpath),
                "site_rel": f"{sid}/{vkey}/",
                "path": vpath,
                "findings": vf,
            })

        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(path, dest, ignore=private_files.copytree_ignore)
        render_submission(sid, path, base, dest, root_rel="../", versions=versions, cur_ver="v1", sheet_status=st_info)
        for v in versions[1:]:
            vdest = dest / v["key"]
            render_submission(sid, v["path"], base, vdest, root_rel="../../", versions=versions, cur_ver=v["key"], sheet_status=st_info)
            if logo and logo.exists():
                try:
                    shutil.copyfile(logo, vdest / "logo.png")
                except Exception:
                    pass
        _ensure_subpage_branding(dest, out_dir, logo, ai_disclaimer.retrospective_info(v1_findings))

        latest = versions[-1]
        latest_path = latest["path"]
        latest_findings = latest["findings"]
        meta = {"id": sid, "versions": [{k: v[k] for k in ("num", "key", "label", "date", "site_rel")} for v in versions]}
        meta["signal"] = desk_signal_raw(latest_findings) or desk_signal_raw(v1_findings)
        meta["doi"] = latest_findings.get("doi", "") or v1_findings.get("doi", "")
        for cand_p in (latest_path / "OUTCOMES.html", path / "OUTCOMES.html"):
            if cand_p.exists():
                t = extract_title(cand_p.read_text(encoding="utf-8"))
                if t:
                    meta["title"] = t
                    break
        meta.setdefault("title", str(sid))
        meta["date"] = latest["date"]
        meta["retrospective"] = bool(ai_disclaimer.retrospective_info(latest_findings))
        meta["sheet_status"] = st_info
        submissions.append(meta)

    if logo and logo.exists():
        try:
            shutil.copyfile(logo, out_dir / "logo.png")
        except Exception:
            pass
    logo_dark = REPO_ROOT / "logo-dark.png"
    if logo_dark.exists():
        try:
            shutil.copyfile(logo_dark, out_dir / "logo-dark.png")
        except Exception:
            pass
    favicon = REPO_ROOT / "favicon.png"
    if favicon.exists():
        try:
            shutil.copyfile(favicon, out_dir / "favicon.png")
        except Exception:
            pass
    tpl_report = REPO_ROOT / "TEMPLATE_Initial_Check_Report.html"
    if tpl_report.exists():
        try:
            shutil.copyfile(tpl_report, out_dir / "TEMPLATE_Initial_Check_Report.html")
        except Exception:
            pass
    for sub_asset in ("checks", "fonts"):
        src_asset = REPO_ROOT / "assets" / sub_asset
        if src_asset.exists():
            dst_asset = out_dir / "assets" / sub_asset
            if dst_asset.exists():
                shutil.rmtree(dst_asset)
            shutil.copytree(src_asset, dst_asset)

    render_about(submissions, out_dir, base, "logo.png")
    render_overview(submissions, out_dir, base, "logo.png")
    render_howto(out_dir)
    skip_note = f", excluded {len(skipped)} declined/withdrawn" if skipped else ""
    print(f"Built site in {out_dir} ({len(submissions)} submission(s){skip_note}; generated index.html, overview.html, how-to.html).")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(REPO_ROOT / "results"))
    ap.add_argument("--out", default=str(REPO_ROOT / "_site"))
    ap.add_argument("--base", default="", help="Prefix the overview links to submissions, e.g. /initialcheck/")
    ap.add_argument("--logo", default=str(REPO_ROOT / "logo.png"))
    ap.add_argument("--sheet-url", default=SHEET_CSV_URL)
    ap.add_argument("--no-sheet-fetch", action="store_true",
                    help="Skip live Google Sheet fetch and use local cache only.")
    ap.add_argument("--update-cache", action="store_true",
                    help="Write fetched public statuses to _tools/sheet_status_cache.json.")
    args = ap.parse_args()
    build(
        Path(args.results), Path(args.out), args.base, Path(args.logo),
        sheet_url=args.sheet_url, fetch_sheet=not args.no_sheet_fetch,
        update_cache=args.update_cache,
    )


if __name__ == "__main__":
    main()
