"""Generate OUTCOMES.html for a submission's initial-check output folder.

The page links to every relevant document (manuscript, all check reports, the
editorial assessment, the filled form, the e-mail templates), gives a one-line
summary of each check, and embeds the two author e-mail templates.

The page uses the R2 ("Replication Research") house style:
  - R2 logo top-left, submission metadata below it, title below that;
  - cornflower-blue horizontal rules (logo blue ``#009dd0``);
  - Carlito / Calibri body font.

Reports are auto-detected by filename. Summaries come from ``summaries.json``
in the output folder (a dict of filename -> one-line summary); any report
without an entry gets a generic line. ``summaries.json`` is created as a
starter template if it does not exist yet.

Optional editorial summary sections (the "Results" / "Prereg vs reported
comparison" blocks shown below the desk-stage signal) are read from the
``outcomes`` key of ``findings.json``, e.g.::

    "outcomes": [
      {"title": "Results", "items": ["line one", "line two"]},
      {"title": "Prereg vs reported comparison (key findings)", "items": [...]}
    ]

Usage (run with the metacheck .venv Python):
    python build_outcomes.py --out <output-folder> --manuscript <manuscript.pdf>
        [--title "Full paper title"] [--submission 10441]
        [--date 2026-10-29] [--logo path/to/logo.png]
        [--agent "opencode"] [--model "DeepSeek-V4-Flash"] [--prompter "Lukas"]
        [--summaries path/to/summaries.json]
"""
import argparse, datetime, json, os, re, sys, html
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))
import run_regcheck  # noqa: E402
import check_icons  # noqa: E402
import private_files  # noqa: E402
import ai_disclaimer  # noqa: E402

STATUS_ALIASES = {"BEFORE": "REVISE", "AFTER": "LATER", "NOTCHK": "NOT CHECKED"}


def normalize_status(raw: str) -> str:
    s = str(raw or "").strip().upper()
    return STATUS_ALIASES.get(s, s)

# Filename pattern -> (section label, kind)
CHECK_PATTERNS = [
    (r"^metacheck_server_report\.html$", "Metacheck (remote server)", "report"),
    (r"^metacheck_report_.*\.html$", "Metacheck (local)", "report"),
    (r"^metacheck_ref_consistency\.html$", "Reference consistency (metacheck)", "report"),
    (r"^chetameck_report_.*\.html$", "ChetaMeck", "report"),
    (r"^plagiarism_report_.*\.html$", "Plagiarism / text overlap", "report"),
    (r"^regcheck_report\.html$", "RegCheck (preregistration comparison)", "report"),
    (r"^REPROCROWD.*\.html$", "ReproCrowd reproducibility", "report"),
    (r"^AUSGABE\.htm$", "SPSS output (author)", "report"),
]
REPRO = r"^REPROAI_REPORT\.html$"


def find_report(out_dir):
    out_dir = Path(out_dir)
    files = [
        p for p in out_dir.rglob("*")
        if p.is_file() and not private_files.is_private(p.name) and not re.match(r"^v\d+$", p.relative_to(out_dir).parts[0], re.IGNORECASE)
    ]
    found = {}
    for p in files:
        name = p.name
        rel = p.relative_to(out_dir).as_posix()
        for pat, label, kind in CHECK_PATTERNS:
            if re.match(pat, name):
                found.setdefault("checks", []).append((rel, label))
                break
        else:
            if re.match(REPRO, name):
                found.setdefault("checks", []).append((rel, "ReproAI reproducibility"))
    return found


def load_summaries(out_dir, explicit):
    p = Path(explicit) if explicit else Path(out_dir) / "summaries.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    # starter template
    template = {"metacheck_server_report.html": "", "REPROAI_REPORT.html": ""}
    p.write_text(json.dumps(template, indent=2, ensure_ascii=False), encoding="utf-8")
    return template


def clean_plain_email(text: str) -> str:
    """Strip Markdown inline-code backticks and **bold** / *italic* wrappers so
    author emails paste cleanly into OJS without stray grave accents."""
    if not text:
        return ""
    s = text.replace("`", "")
    s = re.sub(
        r"(^|[\s(])\*\*(?=\S)([^*\n]*?\S)\*\*(?=[\s).,;:!?]|$)",
        r"\1\2",
        s,
        flags=re.MULTILINE,
    )
    s = re.sub(
        r"(^|[\s(])\*(?=[A-Za-z])([^*\n]*?[A-Za-z0-9])\*(?=[\s).,;:!?]|$)",
        r"\1\2",
        s,
        flags=re.MULTILINE,
    )
    return s


def email_templates(out_dir):
    txt = ""
    for name in ("Email_to_authors.txt", "email_to_authors.txt", "Email_to_authors.md"):
        p = Path(out_dir) / name
        if p.exists():
            txt = clean_plain_email(p.read_text(encoding="utf-8"))
            break
    if not txt:
        return [], []
    # The file separates Option A and Option B with lines of '=' characters.
    # The header line and the body often land in two adjacent parts, so join
    # them (unless the part already contains the body).
    parts = re.split(r"\n=+\n", txt)
    a_txt = b_txt = ""
    for i, part in enumerate(parts):
        s = part.strip()
        if s.startswith("OPTION A") and not a_txt:
            a_txt = s
            if "Subject:" not in a_txt and i + 1 < len(parts):
                a_txt += "\n\n" + parts[i + 1].strip()
        elif s.startswith("OPTION B") and not b_txt:
            b_txt = s
            if "Subject:" not in b_txt and i + 1 < len(parts):
                b_txt += "\n\n" + parts[i + 1].strip()
    return a_txt, b_txt


def link(path, out_dir, label):
    rel = os.path.relpath(path, out_dir).replace("\\", "/")
    return f'<a href="{html.escape(rel)}">{html.escape(label)}</a>'


def copy_logo(out_dir, logo_arg):
    """Copy the R2 logo into the output folder so ``logo.png`` resolves next
    to OUTCOMES.html. Returns the logo path used (or None)."""
    out_dir = Path(out_dir)
    if logo_arg and Path(logo_arg).exists():
        src = Path(logo_arg)
    else:
        # default: <project-root>\logo.png, where project-root = parent of _tools
        proj = Path(__file__).resolve().parent.parent
        src = proj / "logo.png"
    if not src.exists():
        return None
    try:
        dst = out_dir / "logo.png"
        src_bytes = src.read_bytes()
        if not dst.exists() or dst.read_bytes() != src_bytes:
            dst.write_bytes(src_bytes)
        return dst
    except Exception:
        return None


def outcomes_sections(out_dir):
    """Read the optional editorial-summary sections from findings.json."""
    try:
        f = json.loads((Path(out_dir) / "findings.json").read_text(encoding="utf-8"))
    except Exception:
        return []
    secs = f.get("outcomes", [])
    if not isinstance(secs, list):
        return []
    out = []
    for s in secs:
        if not isinstance(s, dict):
            continue
        title = (s.get("title") or "").strip()
        items = s.get("items", [])
        if isinstance(items, str):
            items = [items]
        if title:
            out.append({"title": title, "items": [i for i in items if str(i).strip()]})
    return out


def not_met_rows(out_dir):
    """Return the findings.json form rows whose status is not MET.

    Returns a list of ``(item, status, comment)`` tuples, in insertion order.
    ``status`` is the uppercased raw status (e.g. BEFORE / NOTCHK / ...).
    """
    try:
        f = json.loads((Path(out_dir) / "findings.json").read_text(encoding="utf-8"))
    except Exception:
        return []
    rows = f.get("rows", {})
    if not isinstance(rows, dict):
        return []
    out = []
    for name, v in rows.items():
        if not isinstance(v, dict):
            continue
        status = normalize_status(v.get("status", ""))
        comment = str(v.get("comment", "")).strip()
        if status != "MET":
            out.append((name, status, comment))
    return out


def status_badge(status):
    """Return an HTML badge span for a findings.json row status."""
    norm = normalize_status(status)
    cls = {
        "MET": "met",
        "REVISE": "revise",
        "LATER": "later",
        "NOT CHECKED": "notchk",
        "N/A": "notchk",
    }.get(norm, "other")
    return f'<span class="badge {cls}">{html.escape(norm)}</span>'


def slugify(text):
    """A slug suitable for an HTML fragment id."""
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return text or "section"


def regcheck_setup_banner(out_dir: Path) -> str:
    """Return a prominent RegCheck.app setup-required banner when API key is missing."""
    return run_regcheck.regcheck_setup_banner_from_dir(out_dir, heading_id="regcheck-setup-required")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--manuscript", default=None)
    ap.add_argument("--title", default="")
    ap.add_argument("--submission", default="")
    ap.add_argument("--date", default=None)
    ap.add_argument("--logo", default=None)
    ap.add_argument("--agent", default="")
    ap.add_argument("--model", default="")
    ap.add_argument("--prompter", default="")
    ap.add_argument("--summaries", default=None)
    args = ap.parse_args()

    out_dir = Path(args.out)
    summ = load_summaries(out_dir, args.summaries)
    checks = find_report(out_dir).get("checks", [])
    # sort: metacheck server, metacheck local, chetameck, plagiarism, regcheck, reproai
    order = ["metacheck_server_report", "metacheck_report", "metacheck_ref_consistency",
             "chetameck_report", "plagiarism_report", "regcheck_report", "REPROAI_REPORT"]
    checks.sort(key=lambda c: next((i for i, k in enumerate(order)
                                    if Path(c[0]).name.startswith(k)), 99))

    a_tpl, b_tpl = email_templates(out_dir)
    secs = outcomes_sections(out_dir)
    notmet = not_met_rows(out_dir)

    rows = []
    for rel, label in checks:
        summary = summ.get(Path(rel).name, "").strip()
        rc_data = None
        if Path(rel).name == "regcheck_report.html":
            rc_json = (out_dir / rel).parent / "regcheck_result.json"
            if rc_json.exists():
                try:
                    rc_data = json.loads(rc_json.read_text(encoding="utf-8"))
                except Exception:
                    rc_data = None
        if not summary and rc_data:
            summary = str(rc_data.get("summary_text") or "").strip()
        if not summary:
            summary = "See the report for details."
        summary_html = html.escape(summary)
        if rc_data and rc_data.get("status") == "skipped_no_api_key":
            summary_html = '<span class="badge revise">SETUP REQUIRED</span> ' + summary_html
        icon = check_icons.icon_img(check_icons.engine_for_filename(rel), asset_prefix="inline")
        cell_html = f'<span class="chk-cell">{icon}<a href="{html.escape(rel)}">{html.escape(label)}</a></span>' if icon else f'<a href="{html.escape(rel)}">{html.escape(label)}</a>'
        rows.append(
            f'<tr><td>{cell_html}</td>'
            f'<td>{summary_html}</td></tr>')

    # other documents
    docs = []
    if args.manuscript and Path(args.manuscript).exists():
        docs.append(link(args.manuscript, out_dir, "Manuscript (PDF)"))
    for name, label in [
        ("Editorial_Assessment.md", "Editorial assessment"),
        ("ANNOTATED_manuscript.html", "Annotated manuscript (highlights + comments)"),
        ("Initial Checks _ R2 (FILLED).docx", "Initial-checks form (filled)"),
        ("Initial Checks _ R2 (blank template).docx", "Initial-checks form (blank)"),
        ("Email_to_authors.txt", "E-mail templates (text)"),
        ("findings.json", "Findings (machine-readable)"),
        ("regcheck/regcheck_result.json", "RegCheck results (JSON)"),
        ("INDEX.md", "Index / where-is-what"),
    ]:
        if (out_dir / name).exists():
            docs.append(link(out_dir / name, out_dir, label))
    # revision materials (e.g. an author's pre-review revision), if present
    rev_dir = out_dir / "Pre-Review Revision"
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
                docs.append(link(f, out_dir, rev_labels.get(f.name, f.name)))
    # synthetic dataset (reproducibility check), if present
    seen_docs = set()
    syn_dir = out_dir / "Synthetic data"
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
                seen_docs.add(f.relative_to(out_dir).as_posix())
                docs.append(link(f, out_dir, syn_labels.get(f.name, f.name)))
    # reusable R / Python verification & analysis scripts written during the check
    for f in sorted(out_dir.rglob("*")):
        if not f.is_file() or f.suffix not in (".R", ".r", ".py"):
            continue
        rel_parts = f.relative_to(out_dir).parts
        if not rel_parts or re.match(r"^v\d+$", rel_parts[0], re.IGNORECASE):
            continue
        if "__pycache__" in rel_parts or f.name.startswith("_"):
            continue
        rel_posix = f.relative_to(out_dir).as_posix()
        if rel_posix in seen_docs:
            continue
        seen_docs.add(rel_posix)
        lang = "R" if f.suffix.lower() == ".r" else "Python"
        folder_note = f" ({rel_parts[0]})" if len(rel_parts) > 1 else ""
        docs.append(link(f, out_dir, f"Reusable {lang} script: {f.name}{folder_note}"))

    # desk-stage signal
    signal = ""
    try:
        f = json.loads((out_dir / "findings.json").read_text(encoding="utf-8"))
        for line in f.get("summary", []):
            m = re.search(r"Desk-stage signal:\s*(.+)", line)
            if m:
                signal = m.group(1)
    except Exception:
        pass

    date = args.date or datetime.date.today().isoformat()
    title = html.escape(args.title or "Submission initial checks")
    sub = html.escape(args.submission) if args.submission else "—"
    agent = html.escape(args.agent) if args.agent else "—"
    model = html.escape(args.model) if args.model else "—"
    prompter = html.escape(args.prompter) if args.prompter else "—"

    doc_list = "".join(f"<li>{d}</li>" for d in docs)
    check_table = ("<table><thead><tr><th>Check</th><th>Brief result</th></tr></thead>"
                   f"<tbody>{''.join(rows)}</tbody></table>") if rows else "<p>No check reports found.</p>"

    # Initial-checks form: the items that were NOT met (status != MET).
    legend_html = (
        '<div class="status-legend">'
        '<span><span class="badge met">MET</span> Satisfied</span>'
        '<span><span class="badge revise">REVISE</span> Revise before peer review (desk stage)</span>'
        '<span><span class="badge later">LATER</span> Address during peer review</span>'
        '<span><span class="badge notchk">NOT CHECKED</span> Not checked at desk stage</span>'
        '<span><span class="badge notchk">N/A</span> Not applicable</span>'
        '</div>'
    )
    if notmet:
        nm_rows = "".join(
            f'<tr><td>{status_badge(s)}</td><td>{html.escape(n)}</td>'
            f'<td>{html.escape(c)}</td></tr>' for n, s, c in notmet)
        notmet_html = (
            '<h3 id="not-met">Initial-checks form — items not yet met</h3>'
            f'{legend_html}'
            '<table><thead><tr><th>Status</th><th>Item</th><th>Comment</th></tr></thead>'
            f'<tbody>{nm_rows}</tbody></table>')
    else:
        notmet_html = f'<h3 id="not-met">Initial-checks form — items not yet met</h3>{legend_html}<p class="note">All items met.</p>'

    def block(title_txt, body):
        return (f'<details class="email"><summary>{html.escape(title_txt)}</summary>'
                f'<pre>{html.escape(body)}</pre></details>')

    email_html = ""
    if a_tpl:
        email_html += block("Option A - send back to authors (changes before peer review)", a_tpl)
    if b_tpl:
        email_html += block("Option B - assign to an associate editor", b_tpl)
    if not email_html:
        email_html = "<p>No e-mail templates found (Email_to_authors.txt).</p>"

    # optional editorial summary sections (Results / Prereg comparison, etc.)
    # Each gets an id so the left TOC can link to it.
    secs_html = ""
    toc_sections = []  # (id, label, is_subsection)
    for i, s in enumerate(secs, start=1):
        sid = f"outcome-{i}"
        lis = "".join(f"<li>{html.escape(item)}</li>" for item in s["items"])
        secs_html += f'<h2 id="{sid}">{html.escape(s["title"])}</h2>\n<ul>{lis}</ul>\n'
        toc_sections.append((sid, s["title"], True))

    copy_logo(out_dir, args.logo)
    regcheck_banner = regcheck_setup_banner(out_dir)
    setup_notice_css = run_regcheck.SETUP_NOTICE_CSS

    # --- left-hand table of contents ---
    toc_links = [
        ("documents", "Documents", False),
        ("checks-summary", "Checks summary", False),
    ]
    if notmet:
        toc_links.append(("not-met", "Initial-checks form — not met", False))
    toc_links.append(("desk-signal", "Desk-stage signal", False))
    toc_links.extend(toc_sections)
    toc_links.append(("email-templates", "Author e-mail templates", False))
    def _toc_li(i, l, sub):
        cls = ' class="toc-sub"' if sub else ""
        return f'<li><a{cls} href="#{html.escape(i)}">{html.escape(l)}</a></li>'
    toc_items = "".join(_toc_li(i, l, sub) for i, l, sub in toc_links)
    toc_html = f'<nav class="toc"><h4>Contents</h4><ul>{toc_items}</ul></nav>'

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Initial checks - {title}</title>
<link rel="icon" type="image/png" href="../favicon.png">
<style>
:root{{
  --accent:#009dd0;          /* R2 logo cornflower blue */
  --accent-dark:#00769c;
  --accent-soft:#e6f5fa;
  --ink:#1c2733;
  --ink-soft:#4a5866;
  --muted:#75828f;
  --rule:#cfe8f2;
  --bg:#ffffff;
  --bg-alt:#f6f8fa;
  --sans:"Carlito","Calibri","Segoe UI",Arial,sans-serif;
  --serif:"Carlito","Calibri",Georgia,serif;
}}
*{{box-sizing:border-box}}
html,body{{margin:0;padding:0}}
body{{
  font-family:var(--sans);
  max-width:960px;
  margin:0 auto;
  padding:0 1rem 3rem;
  color:var(--ink);
  line-height:1.55;
  background:var(--bg);
  font-size:16px;
}}
/* --- Header: logo top-left, metadata below it, title below --- */
.r2-header{{
  display:flex;
  flex-direction:column;
  align-items:flex-start;
  padding:1.25rem 0 1rem;
  border-bottom:3px solid var(--accent);
  margin-bottom:.5rem;
}}
.r2-logo{{
  height:56px;
  width:auto;
  display:block;
}}
.r2-meta{{
  display:flex;
  flex-direction:column;
  align-items:flex-start;
  gap:.15rem;
  margin-top:.6rem;
}}
.r2-meta-text{{
  font-size:.8rem;
  line-height:1.45;
  color:var(--ink-soft);
}}
.r2-meta-text .r2-meta-label{{
  font-weight:700;
  color:var(--accent-dark);
  text-transform:uppercase;
  letter-spacing:.03em;
  font-size:.72rem;
}}
.r2-meta-text .r2-meta-date{{
  font-weight:600;
  color:var(--ink);
}}
.r2-meta-kv .r2-meta-key{{
  font-weight:700;
  color:var(--accent-dark);
  text-transform:uppercase;
  letter-spacing:.03em;
  font-size:.72rem;
  margin-right:.35rem;
}}
.r2-brand{{
  margin-top:1.1rem;
}}
.r2-brand h1{{
  font-family:var(--serif);
  font-size:1.55rem;
  line-height:1.2;
  margin:0 0 .3rem;
  color:var(--ink);
  font-weight:700;
}}
.r2-brand .r2-subtitle{{
  color:var(--ink-soft);
  font-size:1rem;
  margin:0;
}}
/* --- Sections --- */
h2{{
  font-family:var(--serif);
  font-size:1.25rem;
  color:var(--ink);
  border-bottom:2px solid var(--accent);
  padding-bottom:.35rem;
  margin:2.2rem 0 .8rem;
}}
h3{{color:var(--ink);font-size:1.05rem;margin:1.2rem 0 .5rem}}
p{{margin:.6rem 0}}
a{{color:var(--accent-dark);text-decoration:none;font-weight:600}}
a:hover{{color:var(--accent);text-decoration:underline}}
/* --- Tables --- */
table{{border-collapse:collapse;width:100%;margin:1rem 0}}
th,td{{border:1px solid var(--rule);padding:.5rem .7rem;text-align:left;vertical-align:top;font-size:.95rem}}
th{{background:var(--accent-soft);color:var(--accent-dark);font-weight:700;border-bottom:2px solid var(--accent)}}
td:first-child{{white-space:nowrap}}
tr:nth-child(even) td{{background:var(--bg-alt)}}
ul{{margin:.5rem 0;padding-left:1.3rem}}
li{{margin:.25rem 0}}
code{{background:var(--bg-alt);padding:.1rem .35rem;border-radius:3px;font-size:.85em;color:var(--accent-dark)}}
/* --- Badges --- */
.badge{{display:inline-block;padding:.15rem .5rem;border-radius:4px;background:var(--accent-soft);color:var(--accent-dark);font-weight:700;border:1px solid var(--rule);font-size:.82rem;white-space:nowrap}}
.badge.met{{background:#e2f3e4;color:#1c7a34;border-color:#bfe3c4}}
.badge.revise,.badge.before{{background:#fff4dd;color:#9a6b00;border-color:#f2dca4}}
.badge.later{{background:#e6f0fa;color:#185a8a;border-color:#b8d4f0}}
.badge.notchk{{background:#eceff1;color:#5c6b73;border-color:#d5dde0}}
.badge.other{{background:var(--accent-soft);color:var(--accent-dark);border-color:var(--rule)}}
.status-legend{{display:flex;flex-wrap:wrap;gap:.45rem 1rem;font-size:.82rem;color:var(--ink-soft);background:var(--bg-alt);border:1px solid var(--rule);border-radius:5px;padding:.5rem .75rem;margin:.45rem 0 .8rem;align-items:center}}
{check_icons.ICON_CSS}
/* --- Two-column layout with left TOC --- */
.layout{{display:flex;gap:2rem;align-items:flex-start}}
.toc{{width:230px;flex-shrink:0;position:sticky;top:1rem;align-self:flex-start;
  max-height:calc(100vh - 2rem);overflow-y:auto;
  background:var(--bg-alt);border:1px solid var(--rule);border-radius:4px;padding:.9rem 1rem 1rem}}
.toc h4{{margin:.2rem 0 .6rem;font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;color:var(--accent-dark)}}
.toc ul{{list-style:none;margin:0;padding:0}}
.toc li{{margin:.18rem 0}}
.toc a{{display:block;font-weight:600;font-size:.9rem;padding:.22rem .5rem;border-left:3px solid transparent;border-radius:0 4px 4px 0;transition:background-color .15s ease,border-color .15s ease,color .15s ease}}
.toc a:hover{{background:rgba(0,157,208,.07);text-decoration:none}}
.toc a.active{{background:var(--accent-soft);border-left-color:var(--accent);color:var(--ink);font-weight:700}}
.toc a.toc-sub{{font-weight:400;color:var(--ink-soft);padding-left:.85rem}}
.toc a.toc-sub.active{{color:var(--ink);font-weight:600}}
.content{{flex:1;min-width:0}}
.content h2[id],.content h3[id]{{scroll-margin-top:1rem}}
@media(max-width:760px){{.layout{{flex-direction:column}}.toc{{width:auto;position:static;max-height:none;overflow:visible}}}}
/* --- Email templates --- */
details.email{{border:1px solid var(--rule);border-left:4px solid var(--accent);border-radius:4px;margin:.7rem 0;padding:.5rem .9rem;background:var(--bg-alt)}}
details.email summary{{cursor:pointer;font-weight:700;color:var(--accent-dark)}}
details.email pre{{white-space:pre-wrap;font-family:"Carlito",Consolas,monospace;font-size:.85rem;color:var(--ink)}}
.note{{color:var(--muted);font-size:.9rem}}
hr{{border:none;border-top:2px solid var(--accent);margin:1.5rem 0}}
{setup_notice_css}
</style></head><body>

<header class="r2-header">
  <img src="logo.png" alt="Replication Research (R2)" class="r2-logo">
  <div class="r2-meta">
    <div class="r2-meta-text">
      <div class="r2-meta-label">Submission</div>
      <div class="r2-meta-date">{sub}</div>
      <div>{date}</div>
      <div class="r2-meta-kv"><span class="r2-meta-key">Agent</span> {agent}</div>
      <div class="r2-meta-kv"><span class="r2-meta-key">Model</span> {model}</div>
      <div class="r2-meta-kv"><span class="r2-meta-key">Prompter</span> {prompter}</div>
      <div class="r2-meta-kv"><span class="r2-meta-key">Generated</span> <code>_tools/build_outcomes.py</code></div>
    </div>
  </div>
  <div class="r2-brand">
    <h1>Initial editorial checks</h1>
    <p class="r2-subtitle">{title}</p>
  </div>
</header>

<div class="layout">
{toc_html}
<main class="content">
{ai_disclaimer.disclaimer_html()}
{ai_disclaimer.retrospective_html(ai_disclaimer.retrospective_info_from_dir(out_dir))}
{regcheck_banner}
<h2 id="documents">Documents</h2>
<ul>{doc_list}</ul>
<h2 id="checks-summary">Checks summary</h2>
{check_table}
{notmet_html}
<h2 id="desk-signal">Desk-stage signal</h2>
<p><span class="badge">{html.escape(signal) if signal else "not recorded"}</span></p>
{secs_html}
<h2 id="email-templates">Author e-mail templates</h2>
{email_html}
</main>
</div>
<script>
(function(){{
  var nav=document.querySelector('nav.toc'); if(!nav) return;
  var links=Array.prototype.slice.call(nav.querySelectorAll('a[href^="#"]'));
  var pairs=[];
  links.forEach(function(a){{
    var id=a.getAttribute('href').slice(1);
    var el=id?document.getElementById(id):null;
    if(el){{ pairs.push({{a:a,el:el}}); }}
  }});
  if(!pairs.length) return;
  var current=null;
  function setActive(a){{
    if(current===a) return;
    pairs.forEach(function(p){{
      var isAct=(p.a===a);
      p.a.classList.toggle('active', isAct);
      if(isAct){{ p.a.setAttribute('aria-current','location'); }}
      else {{ p.a.removeAttribute('aria-current'); }}
    }});
    current=a;
  }}
  var ticking=false;
  function update(){{
    ticking=false;
    var threshold=120;
    var active=pairs[0].a;
    for(var i=0;i<pairs.length;i++){{
      if(pairs[i].el.getBoundingClientRect().top<=threshold){{ active=pairs[i].a; }}
    }}
    var atBottom=(window.innerHeight+window.scrollY)>=(document.documentElement.scrollHeight-4);
    var lastTop=pairs[pairs.length-1].el.getBoundingClientRect().top;
    if(atBottom && lastTop<window.innerHeight*0.85){{ active=pairs[pairs.length-1].a; }}
    setActive(active);
  }}
  function onScroll(){{ if(!ticking){{ ticking=true; window.requestAnimationFrame(update); }} }}
  window.addEventListener('scroll', onScroll, {{passive:true}});
  window.addEventListener('resize', onScroll, {{passive:true}});
  window.addEventListener('hashchange', update);
  links.forEach(function(a){{ a.addEventListener('click', function(){{ setActive(a); }}); }});
  update();
}})();
</script>
</body></html>"""
    (out_dir / "OUTCOMES.html").write_text(page, encoding="utf-8")
    print("Wrote", out_dir / "OUTCOMES.html")


if __name__ == "__main__":
    main()
