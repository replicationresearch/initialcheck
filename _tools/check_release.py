"""Test a result folder before it is published, or the tools before a check.

    python _tools/check_release.py --preflight    # before a check: which tools work?
    python _tools/check_release.py 031            # before a push: is results/031 ready?

Everything in results/ is public. This script looks for confidential content and
for contradictions between findings.json, the registers, the assessment and the
emails. The rules are in AGENTS.md section 4 and in CHECK_RUNBOOK.md Steps 2b, 4c
and 6. Errors must be fixed (exit code 1), warnings need a look.

A pass does not mean that the assessment is right. It means that the known
mistakes of earlier checks were not found. Runs with plain Python (stdlib).
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import unquote

TOOLS = Path(__file__).resolve().parent
REPO_ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import _config  # noqa: E402
import private_files  # noqa: E402

STATUSES = ("MET", "REVISE", "LATER", "NOT CHECKED", "N/A")
CLEAR = "CLEARLY_WITHIN_SCOPE_FOR_REVIEW"
MINOR = "WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW"
SEND_BACK = "WITHIN_SCOPE_BUT_SEND_BACK_FOR_DATA_AND_CODE"
PENDING = "WITHIN_SCOPE_PENDING_DISCIPLINE_DECISION"
BORDERLINE = "BORDERLINE_SCOPE_OR_TRANSPARENCY"
SIGNALS = (CLEAR, MINOR, SEND_BACK, PENDING, BORDERLINE)
SEVERITIES = ("P0", "P1", "P2", "P3", "NOTE")
BLOCKERS = ("P0", "P1")

ASSESSMENT = "Editorial_Assessment.md"
EMAIL = "Email_to_authors.txt"
FORM = "Initial Checks _ R2 (FILLED).docx"
BLANK_FORM = REPO_ROOT / "Initial Checks _ R2 (blank template).docx"
BUILT_FILES = ("OUTCOMES.html", FORM)  # made from findings.json and the texts
EDITOR_PLACEHOLDERS = {"[Editor Name]"}  # the editor fills this in before sending
OLD_FORM_RECORD = "18229852"  # Zenodo record of form v1.01
MAX_POINTS = 10
MAX_WORDS = 1000

TEXT_SUFFIXES = {".md", ".txt", ".json", ".html", ".htm", ".svg", ".xml", ".csv", ".tsv", ".log",
                 ".r", ".rmd", ".qmd", ".py", ".sps", ".do", ".yml", ".yaml"}

# ---------------------------------------------------------------------------
# Patterns
# ---------------------------------------------------------------------------
LOCAL_PATH_RE = re.compile(
    r"\b[A-Za-z]:[\\/]+Users[\\/]+(?![<\[]|you\b|user\b|username\b|name\b|\.\.\.)[^\\/\s\"'<>|]+"
    r"|(?<![\w.:/])/(?:home|Users)/(?!you\b|user\b|username\b|name\b)[A-Za-z][\w.-]*/", re.IGNORECASE)
KEY_RE = re.compile(r"\brc_live_[A-Za-z0-9]{8,}|\bsk-[A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{20,}")
CLOUD_RE = re.compile(
    r"https?://[^\s\"'<>)]*(?:sciebo\.de|dropbox\.com|drive\.google\.com|docs\.google\.com|onedrive\.live\.com"
    r"|1drv\.ms|sharepoint\.com|wetransfer\.com|icloud\.com)|[?&]view_only=\w+", re.IGNORECASE)
EMAIL_RE = re.compile(r"[\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PUBLIC_EMAILS = {"contact@replicationresearch.org", "you@example.org", "noreply@anthropic.com"}
CONFIDENTIAL_RE = re.compile(
    r"cover[\s_-]*letter|decision\s+letter|\b(?:in|from|with|of)\s+(?:your|their|the\s+authors?['’]?s?)\s+letter\b"
    r"|(?:suggested|recommended|opposed|proposed)\s+reviewers?\b|reviewers?\s+suggestions?"
    r"|\binvit\w+\b[^.\n]{0,60}?\b(?:to\s+(?:peer[\s-])?review|as\s+(?:an?\s+)?(?:peer\s+)?reviewers?)\b"
    r"|\b(?:prior|previous|earlier)[\s-]reviews?\b(?!\s+(?:of|on|article|paper))|\breviews?\.(?:pdf|docx?)\b",
    re.IGNORECASE)
PERSON_ID_KEY_RE = re.compile(
    r"(?:participant|subject|respondent|prolific|mturk|worker|person)s?[ _-]?(?:id|ids|code|codes)$|(?:^|[ _-])p?ids$",
    re.IGNORECASE)
OTHER_ID_KEY_RE = re.compile(r"finding|claim|target|shared_difference|call_id|patch|table|figure|model|stud(?:y|ies)|paper|ref|section|doi|pmid|osf|row|item|check", re.IGNORECASE)
PERSON_ID_TEXT_RE = re.compile(
    r"(?<![\w-])(?:participant|subject|respondent|prolific|case)?[ _-]?IDs?\s*"
    r"(?:(?:={1,2}|:|#)\s*[\"'`]?\d{2,}|[\"'`]?\d{4,})(?![-/]?\d)", re.IGNORECASE)
OTHER_ID_WORD_RE = re.compile(  # "file ID 1234567" or "ethics approval (ID 1234)" is no participant
    r"(?:file|data(?:set)?|ethics|approval|irb|protocol|committee|submission|ojs|ms|record|project|trial|registration"
    r"|article|item|study|model|table|row|job|osf|doi)\W*$", re.IGNORECASE)
SMALL_GROUP_RE = re.compile(r"(?<![\w.])n\s*={1,2}\s*[1-4](?![\d.,]*\d)(?!\s*[*×])")
FINDING_ID_RE = re.compile(r"^[A-Z]{2,}[A-Z0-9-]*-?\d+$")
HUMAN_CLAIM_RE = re.compile(
    r"\b(?:checked|verified|reviewed|confirmed|approved)\s+(?:manually\s+)?by\s+(?:an?\s+|the\s+|our\s+)?"
    r"(?:human|person|editors?|editorial|associate\s+editor|handling\s+editor)", re.IGNORECASE)
AI_RE = re.compile(r"\bAI\b|artificial intelligence|\blanguage model", re.IGNORECASE)
AI_CAUTION_RE = re.compile(
    r"\b(?:makes?|may|can|might|could)\b[^.\n]{0,25}\b(?:mistakes?|errors?|wrong|incorrect|inaccurate)\b", re.IGNORECASE)
QUOTE_RE = re.compile(r"[\"“]([^\"“”]*)[\"”]")
ABSENCE_RE = re.compile(
    r"\bno\b|\bnot\b|\bmissing\b|\babsent\b|\bnowhere\b|\bwithout\b|\bsearched\b|\blacks?\b|\bnone\b", re.IGNORECASE)
DATE_LINE_RE = re.compile(r"\*\*Assessment date:\*\*\s*\d{4}-\d{2}-\d{2}")
DATA_URI_RE = re.compile(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=\s]+")


class Report:
    """Collects errors and warnings, each with the file it belongs to."""

    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where: str, text: str):
        self.errors.append(f"{where}: {text}")

    def warn(self, where: str, text: str):
        self.warnings.append(f"{where}: {text}")


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")


def read_json(path: Path):
    try:
        return json.loads(read_text(path))
    except (OSError, ValueError):
        return None


def flat(obj) -> str:
    """All strings of a nested JSON value as one text."""
    if isinstance(obj, dict):
        return "\n".join(flat(v) for v in obj.values())
    if isinstance(obj, list):
        return "\n".join(flat(v) for v in obj)
    return str(obj) if obj is not None else ""


def row_key(name: str) -> str:
    return "".join(str(name).casefold().split())


def sample(matches, limit: int = 3) -> str:
    seen = list(dict.fromkeys(m if isinstance(m, str) else m.group(0) for m in matches))
    more = f" and {len(seen) - limit} more" if len(seen) > limit else ""
    return ", ".join(repr(s[:80]) for s in seen[:limit]) + more


def quotes(text: str, min_words: int = 1) -> list[str]:
    """Passages in double quotes. Short ones are paired too, so that the pairs do not shift."""
    return [q.strip() for q in QUOTE_RE.findall(text) if len(q.strip()) >= 12 and len(q.split()) >= min_words]


def mentions(text: str, finding_id: str) -> bool:
    return bool(re.search(rf"(?<![\w-]){re.escape(finding_id)}(?![\w-]*\d)", text))


def newest_version(folder: Path) -> Path:
    """results/<id>/ or its highest v2, v3, ... subfolder with a findings.json."""
    versions = [(int(p.name[1:]), p) for p in folder.iterdir()
                if p.is_dir() and re.fullmatch(r"v\d+", p.name, re.IGNORECASE) and (p / "findings.json").exists()]
    return max(versions)[1] if versions else folder


def rel(path: Path, folder: Path) -> str:
    return path.relative_to(folder).as_posix()


# ---------------------------------------------------------------------------
# Confidential content (whole folder, all versions)
# ---------------------------------------------------------------------------
def is_written_by_agent(name: str) -> bool:
    """Texts and scripts of this check, as opposed to tool reports and copies of the manuscript."""
    folders, _, file = f"/{name}".rpartition("/")
    if any(f"/{tool}/" in f"{folders}/" for tool in ("metacheck_run", "regcheck")):
        return False
    return "manuscript" not in file.lower()


def is_reprocrowd_report(name: str) -> bool:
    """Copied from ReproCrowd as it is: it quotes the manuscript, and nobody edits it."""
    return "ReproCrowd check/" in name and not name.endswith("risk_register.json")


def person_ids(obj):
    """Yield (key, count) for lists of participant IDs in a JSON value."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            is_person = PERSON_ID_KEY_RE.search(str(key)) and not OTHER_ID_KEY_RE.search(str(key))
            if is_person and isinstance(value, (list, dict)) and value:
                entries = [str(v) for v in value]
                if not all(FINDING_ID_RE.match(v) for v in entries):
                    yield str(key), len(entries)
            yield from person_ids(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from person_ids(value)


def check_docx(path: Path, name: str, report: Report) -> str:
    """Report tracked changes and comments, return the text of the document."""
    try:
        with zipfile.ZipFile(path) as doc:
            names = doc.namelist()
            body = doc.read("word/document.xml").decode("utf-8", errors="replace")
    except (OSError, KeyError, zipfile.BadZipFile):
        report.warn(name, "cannot be opened as a Word file")
        return ""
    if re.search(r"<w:(?:ins|del|moveFrom|moveTo)\b", body):
        report.error(name, "contains tracked changes, do not publish it")
    if any(re.fullmatch(r"word/comments\w*\.xml", n) for n in names):
        report.error(name, "contains comments, do not publish it")
    return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", body)))


def check_confidential(folder: Path, report: Report, manuscript: str = ""):
    # What the blank form itself says is no text of this check.
    form = {line.strip() for line in check_docx(BLANK_FORM, "", Report()).split("\n")}
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        name = rel(path, folder)
        suffix = path.suffix.lower()
        if private_files.is_private(name):
            report.error(name, "looks like private correspondence, remove it")
            continue
        if suffix == ".docx":
            text = "\n".join(line for line in check_docx(path, name, report).split("\n") if line.strip() not in form)
        elif suffix in TEXT_SUFFIXES:
            text = DATA_URI_RE.sub("", read_text(path))
        else:
            continue
        own = is_written_by_agent(name)
        copied = is_reprocrowd_report(name)
        built = path.name in BUILT_FILES

        for pattern, message in ((KEY_RE, "contains an API key"), (LOCAL_PATH_RE, "contains a local user path")):
            found = list(pattern.finditer(text))
            if found and pattern is KEY_RE:
                report.error(name, message)
            elif found:
                report.error(name, f"{message}: {sample(found)}")
        found = list(CLOUD_RE.finditer(text))
        if found:
            report.warn(name, f"private cloud or view-only link, keep it only if the public preprint has it: {sample(found)}")

        if own:
            found = [m.group(0) for m in CONFIDENTIAL_RE.finditer(text)]
            if found and all(normalise(m) in manuscript for m in found):
                report.warn(name, f"mentions {sample(found)}. The manuscript does too, check that only the study is meant")
            elif found and copied:
                report.warn(name, f"mentions {sample(found)}. Look at the passage: a quote from the manuscript may stay, "
                                  "anything known only from confidential files must not be published")
            elif found and built:
                report.error(name, f"mentions confidential files ({sample(found)}), correct the sources and build it again")
            elif found:
                report.error(name, f"mentions confidential files ({sample(found)}). Remove the passage, "
                                   "what you know only from there goes to the editor in chat")
            if OLD_FORM_RECORD in text and not built:
                report.error(name, f"links the outdated form (Zenodo record {OLD_FORM_RECORD})")
            if copied or suffix in (".md", ".txt", ".json"):
                found = [m for m in EMAIL_RE.finditer(text) if m.group(0).lower() not in PUBLIC_EMAILS]
                if found and copied:
                    report.error(name, f"contains {len(found)} email address(es). Remove them from the copy, "
                                       "or import again with --no-reports")
                elif found:
                    report.error(name, f"contains {len(found)} email address(es)")
            plain = re.sub(r"<[^>]+>", "", text) if suffix in (".html", ".svg") else text
            found = [m for m in PERSON_ID_TEXT_RE.finditer(plain)
                     if not OTHER_ID_WORD_RE.search(plain[max(0, m.start() - 25):m.start()])]
            if found:
                report.error(name, f"names {len(found)} participant ID(s) in the text, publish counts only")
            if suffix in (".md", ".txt", ".json", ".html"):
                found = [m.group(0) for m in SMALL_GROUP_RE.finditer(text) if normalise(m.group(0)) not in manuscript]
                if found:
                    report.warn(name, f"names a group below 5 people ({sample(found)}), allowed only if the manuscript prints it")
        if suffix == ".json":
            for key, count in person_ids(read_json(path)):
                report.error(name, f"lists {count} participant ID(s) under \"{key}\", publish counts only")
        if suffix in (".csv", ".tsv") and "Synthetic data" not in name:
            header = re.split(r"[,;\t]", text.split("\n", 1)[0])
            if any(PERSON_ID_KEY_RE.search(h.strip(" \"'")) for h in header):
                report.warn(name, "looks like data of single participants, publish it only if it is public and licensed")


# ---------------------------------------------------------------------------
# Licence
# ---------------------------------------------------------------------------
def licence_class(text: str) -> str:
    t = re.sub(r"[-_]+", " ", str(text or "")).lower().strip()
    if not t:
        return "missing"
    if re.search(r"\bcc ?by\b|creative commons attribution", t):
        return "nd" if re.search(r"\bnd\b|no ?deriv", t) else "open"
    if re.search(r"\bcc ?0\b|public domain", t):
        return "open"
    if re.search(r"\bno\b|none|unknown|reserved|arxiv|exclusive|not (?:stated|specified|given)", t):
        return "closed"
    return "unclear"


def check_licence(root: Path, findings: dict, report: Report):
    preprint = findings.get("preprint")
    licence = preprint.get("license", "") if isinstance(preprint, dict) else ""
    kind = licence_class(licence)
    copies = [n for n in ("manuscript.pdf",) if (root / n).exists()]
    derived = [n for n in ("ANNOTATED_manuscript.html", "metacheck_run/manuscript.xml") if (root / n).exists()]
    if kind == "missing":
        report.error("findings.json", "preprint licence is not recorded (preprint.license, see Runbook Step 2b)")
    elif kind == "closed" and copies + derived:
        report.error("findings.json", f"licence \"{licence}\" does not allow copies, remove {', '.join(copies + derived)}")
    elif kind == "nd" and derived:
        report.error("findings.json", f"licence \"{licence}\" does not allow edited versions, remove {', '.join(derived)}")
    if kind == "closed" and any((root / "ReproCrowd check").glob("*/report.html")):
        report.warn("findings.json", f"licence \"{licence}\" does not allow copies, and the ReproCrowd reports quote the "
                                     "manuscript. Short quotes may stay, otherwise import again with --no-reports")
    if kind == "unclear":
        report.warn("findings.json", f"licence \"{licence}\" is not known to this script, check whether it allows copies")


# ---------------------------------------------------------------------------
# findings.json and registers
# ---------------------------------------------------------------------------
def template_rows() -> dict:
    template = read_json(TOOLS / "findings_template.json") or {}
    return template.get("rows", {})


def check_rows(findings: dict, report: Report) -> dict:
    """Return {status: [row, ...]} for the valid rows."""
    where = "findings.json"
    rows = findings.get("rows")
    by_status: dict[str, list[str]] = {}
    if not isinstance(rows, dict):
        report.error(where, "has no \"rows\"")
        return by_status
    expected = {row_key(k): (k, v) for k, v in template_rows().items()}
    present = {row_key(k) for k in rows}
    missing = [name for key, (name, _) in expected.items() if key not in present]
    if missing:
        report.error(where, f"missing rows: {', '.join(missing)}")
    no_reason, no_quote = [], []
    for name, row in rows.items():
        label = f"row \"{name}\""
        if row_key(name) not in expected:
            report.warn(where, f"{label} is not part of the form, move it to \"outcomes\"")
        status = str(row.get("status", "")).strip().upper() if isinstance(row, dict) else ""
        comment = str(row.get("comment", "")).strip() if isinstance(row, dict) else ""
        if status not in STATUSES:
            report.error(where, f"{label} has the status \"{status}\", allowed are {', '.join(STATUSES)}")
            continue
        by_status.setdefault(status, []).append(name)
        default = str(expected.get(row_key(name), ("", {}))[1].get("comment", "")).strip()
        if not comment:
            report.error(where, f"{label} has no comment")
        elif default and comment == default and status != "NOT CHECKED":
            report.error(where, f"{label} still has the comment of the template")
        if status == "REVISE" and "blocks review:" not in comment.lower():
            no_reason.append(name)
        if status in ("REVISE", "LATER") and not quotes(comment) and not ABSENCE_RE.search(comment):
            no_quote.append(name)
    if no_reason:
        report.error(where, f"REVISE without a reason (\"Blocks review: ...\"): {', '.join(no_reason)}")
    if no_quote:
        report.warn(where, f"REVISE or LATER without a quote from the manuscript: {', '.join(no_quote)}")
    return by_status


def iter_register_entries(obj):
    if isinstance(obj, list):
        if any(isinstance(x, dict) and ("severity" in x or "sev" in x) for x in obj):
            yield from (x for x in obj if isinstance(x, dict))
        return
    if isinstance(obj, dict):
        for value in obj.values():
            yield from iter_register_entries(value)


def check_registers(folder: Path, report: Report) -> dict:
    """Check all registers of all versions. Return the open P0/P1 as {id: severity}."""
    open_blockers: dict[str, str] = {}
    first_seen: dict[str, tuple[str, str]] = {}
    for path in sorted(folder.rglob("*.json")):
        if "register" not in path.name.lower():
            continue
        name = rel(path, folder)
        data = read_json(path)
        if data is None:
            report.error(name, "is not valid JSON")
            continue
        if isinstance(data, dict) and "main_results" in data and data["main_results"] is None:
            computational = (data.get("checks") or {}).get("computational") or {}
            if computational.get("package_status"):
                report.error(name, "the main results are not named, import again with --main (Runbook Step 3b)")
        without_status = 0
        for entry in iter_register_entries(data):
            fid = str(entry.get("id") or "").strip()
            severity = str(entry.get("severity") or entry.get("sev") or "").strip().upper()
            status = str(entry.get("status") or "").strip().lower()
            title = str(entry.get("title") or entry.get("claim") or "").strip()
            if severity not in SEVERITIES:
                report.warn(name, f"{fid or 'entry'} has the severity \"{severity}\", allowed are {', '.join(SEVERITIES)}")
            if not status:
                without_status += 1
            elif status not in ("open", "resolved", "rejected"):
                report.error(name, f"{fid} has the status \"{status}\", allowed are open, resolved, rejected")
            if status in ("resolved", "rejected"):
                lacking = [k for k in ("resolved_on", "resolved_by", "resolution") if not str(entry.get(k) or "").strip()]
                if lacking:
                    report.error(name, f"{fid} is {status} but has no {', '.join(lacking)}")
                continue
            if severity not in BLOCKERS:
                continue
            if not fid:
                report.error(name, f"an open {severity} has no \"id\"")
                continue
            if fid in open_blockers and first_seen[fid] != (name, title):
                report.error(name, f"{fid} is also used in {first_seen[fid][0]}, give every finding its own ID")
            first_seen.setdefault(fid, (name, title))
            open_blockers[fid] = severity
        if without_status:
            report.warn(name, f"{without_status} entries have no status and count as open")
    return open_blockers


def find_signal(findings: dict, report: Report) -> str:
    where = "findings.json"
    summary = findings.get("summary")
    if not isinstance(summary, list) or not all(isinstance(s, str) for s in summary):
        report.error(where, "\"summary\" must be a list of paragraphs")
        return ""
    found = [m.group(1) for s in summary for m in [re.search(r"Desk-stage signal:\s*([A-Z_]+)", s)] if m]
    if len(found) != 1:
        report.error(where, f"\"summary\" needs exactly one line \"Desk-stage signal: ...\" (found {len(found)})")
        return ""
    if found[0] not in SIGNALS:
        report.error(where, f"unknown desk-stage signal \"{found[0]}\"")
        return ""
    return found[0]


def check_signal(signal: str, by_status: dict, blockers: dict, report: Report):
    where = "findings.json"
    revise = by_status.get("REVISE", [])
    open_list = ", ".join(f"{fid} ({sev})" for fid, sev in blockers.items())
    if blockers and not revise:
        report.error(where, f"open finding(s) {open_list}, but no row is REVISE")
    if not signal or signal == PENDING:
        return
    if blockers and signal in (MINOR, CLEAR):
        report.error(where, f"signal {signal} is not possible while {open_list} is open (Runbook Step 4c, table 5)")
    if revise and signal == CLEAR:
        report.error(where, f"signal {CLEAR}, but {len(revise)} row(s) are REVISE")
    if not revise and signal != CLEAR:
        report.error(where, f"signal {signal}, but no row is REVISE")
    if signal == SEND_BACK and not any("data" in row_key(r) or "code" in row_key(r) for r in revise):
        report.error(where, f"signal {SEND_BACK}, but no data or code row is REVISE")


# ---------------------------------------------------------------------------
# Texts
# ---------------------------------------------------------------------------
def parse_email(text: str):
    """Same structure as build_site.parse_email: preamble, {letter: body}."""
    chunks = re.split(r"^={3,}[ \t]*$", text, flags=re.MULTILINE)
    options: dict[str, str] = {}
    for i, chunk in enumerate(chunks[:-1]):
        head = re.match(r"^OPTION\s+([AB])\s*[—\-–:]\s*(.+)$", chunk.strip(), re.IGNORECASE)
        if head:
            options[head.group(1).upper()] = chunks[i + 1].strip()
    return chunks[0].strip(), options


def split_points(body: str):
    """Text around the numbered points, and the points themselves."""
    lines = body.split("\n")
    starts = [i for i, line in enumerate(lines) if re.match(r"^\s*\d+\.\s", line)]
    if not starts:
        return body, []
    end = next((i for i in range(starts[-1], len(lines)) if not lines[i].strip()), len(lines))
    points = ["\n".join(lines[a:b]).strip() for a, b in zip(starts, starts[1:] + [end])]
    return "\n".join(lines[:starts[0]] + lines[end:]), points


def template_placeholders() -> set:
    text = read_text(TOOLS / "Email_to_authors_template.txt")
    return set(re.findall(r"\[[^\[\]\n]+\]", text))


def check_email(root: Path, signal: str, by_status: dict, blockers: dict, report: Report):
    path = root / EMAIL
    if not path.exists():
        return
    text = read_text(path)
    preamble, options = parse_email(text)
    for letter in "AB":
        if letter not in options:
            report.error(EMAIL, f"Option {letter} is missing or its heading has a different format")
    left = sorted(p for p in template_placeholders() - EDITOR_PLACEHOLDERS if p in text)
    if left:
        report.error(EMAIL, f"placeholders are not filled in: {sample(left, 5)}")
    if "`" in text or re.search(r"\*\*\S", text):
        report.error(EMAIL, "contains Markdown (backticks or **), plain text only")

    recommended = re.search(r"Recommended:\s*Option\s+([AB])", preamble, re.IGNORECASE)
    if not recommended:
        report.error(EMAIL, "the preamble does not say \"Recommended: Option A\" or \"Option B\"")
    elif signal and signal != PENDING:
        expected = "B" if signal == CLEAR else "A"
        if recommended.group(1).upper() != expected:
            report.error(EMAIL, f"recommends Option {recommended.group(1).upper()}, but {signal} leads to Option {expected}")

    for letter, body in options.items():
        # In Option B everything is numbered, so only the text before the list counts.
        around = split_points(body)[0] if letter == "A" else re.split(r"(?m)^\s*1\.\s", body)[0]
        if not AI_RE.search(around):
            report.error(EMAIL, f"Option {letter} does not say that an AI wrote it")
        elif not AI_CAUTION_RE.search(around):
            report.error(EMAIL, f"Option {letter} does not say that AI makes mistakes")

    if "A" in options:
        points = split_points(options["A"])[1]
        words = len(options["A"].split())
        if len(points) > MAX_POINTS:
            report.error(EMAIL, f"Option A has {len(points)} numbered points, at most {MAX_POINTS} (combine them or move them to LATER)")
        if words > MAX_WORDS:
            report.warn(EMAIL, f"Option A has {words} words, aim for about 900")
        if by_status.get("REVISE") and not points:
            report.error(EMAIL, "rows are REVISE, but Option A has no numbered points")
    for fid, severity in blockers.items():
        if not mentions(text, fid):
            report.error(EMAIL, f"open {severity} {fid} is not mentioned")


def check_assessment(root: Path, signal: str, blockers: dict, report: Report):
    path = root / ASSESSMENT
    if not path.exists():
        return
    text = read_text(path)
    if not DATE_LINE_RE.search(text):
        report.error(ASSESSMENT, "needs the line \"**Assessment date:** YYYY-MM-DD\" in exactly this spelling")
    if not AI_RE.search(text[:3000]):
        report.error(ASSESSMENT, "does not say at the top that an AI wrote it")
    if not re.search(r"(?im)^#+\s.*\bnot\s+(?:been\s+)?(?:check|perform|verif)", text):
        report.error(ASSESSMENT, "has no section on what was not checked")
    signoff = re.search(r"(?im)^#+\s*Editor sign-off\s*$", text)
    if not signoff:
        report.error(ASSESSMENT, "has no section \"Editor sign-off\"")
    elif text[signoff.end():].lower().count("pending") < 3:
        report.warn(ASSESSMENT, "the editor sign-off is filled in, only a person may do that")
    left = [p for p in ("[coding agent]", "[model]", "YYYY-MM-DD") if p in text]
    if left:
        report.error(ASSESSMENT, f"placeholders are not filled in: {', '.join(left)}")
    if signal and signal not in text:
        report.error(ASSESSMENT, f"does not contain the signal of findings.json ({signal})")
    others = [s for s in SIGNALS if s != signal and s in text]
    if signal and others:
        report.warn(ASSESSMENT, f"also contains another signal: {', '.join(others)}")
    for fid, severity in blockers.items():
        if not mentions(text, fid):
            report.error(ASSESSMENT, f"open {severity} {fid} is not mentioned")


def normalise(text: str) -> str:
    text = html.unescape(text).lower()
    text = re.sub(r"(\w)[-­]\s*\n\s*(\w)", r"\1\2", text)
    text = text.replace("–", "-").replace("—", "-").replace("−", "-").replace("’", "'").replace("‘", "'")
    return re.sub(r"[^\w%.<>=-]+", " ", text).strip()


def read_manuscript(root: Path, xml: Path | None) -> str:
    source = xml or root / "metacheck_run" / "manuscript.xml"
    return normalise(re.sub(r"<[^>]+>", " ", read_text(source))) if source.exists() else ""


def check_quotes(manuscript: str, findings: dict, report: Report):
    """Quotes in the REVISE and LATER rows must occur in the manuscript."""
    if not manuscript:
        report.warn("findings.json", "quotes were not compared with the manuscript (no manuscript.xml, see --manuscript-xml)")
        return
    rows = findings.get("rows") if isinstance(findings.get("rows"), dict) else {}
    for name, row in rows.items():
        if not isinstance(row, dict) or str(row.get("status", "")).upper() not in ("REVISE", "LATER"):
            continue
        unknown = [q for q in quotes(str(row.get("comment", "")), min_words=4)
                   if not all(normalise(part) in manuscript for part in re.split(r"\s*(?:…|\[?\.\.\.\]?)\s*", q))]
        if unknown:
            report.warn("findings.json", f"row \"{name}\": not found in the manuscript text: {sample(unknown)}")


def check_links(root: Path, report: Report):
    path = root / "OUTCOMES.html"
    if not path.exists():
        return
    text = DATA_URI_RE.sub("", read_text(path))
    dead = []
    for target in re.findall(r"(?:href|src)=\"([^\"]*)\"", text):
        target = html.unescape(target).strip()
        if not target or target.startswith("#") or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.IGNORECASE):
            continue
        local = unquote(re.split(r"[?#]", target)[0])
        # The site build puts favicon.png and the logos next to the result folders.
        shared = local.startswith("../") and (REPO_ROOT / re.sub(r"^(?:\.\./)+", "", local)).exists()
        if local and not shared and not (root / local).exists():
            dead.append(local)
    if dead:
        report.error("OUTCOMES.html", f"links to missing files, build it again: {sample(dead)}")


# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------
def check_release(sid: str, results: Path, cache: Path | None = None, xml: Path | None = None) -> Report:
    report = Report()
    folder = results / sid
    cache = cache or TOOLS / "sheet_status_cache.json"
    info = (read_json(cache) or {}).get(str(int(sid)) if sid.isdigit() else sid) or {}
    if info.get("bucket") in ("declined", "withdrawn"):
        report.error(sid, f"the submission is {info['bucket']}, it must not have a result folder")
    if not folder.is_dir():
        report.error(sid, f"folder not found: {folder.name} in {results.name}")
        return report
    root = newest_version(folder)
    manuscript = read_manuscript(root, xml)
    check_confidential(folder, report, manuscript)
    for name in ("findings.json", ASSESSMENT, EMAIL, "OUTCOMES.html", FORM):
        if not (root / name).exists():
            report.error(name, "is missing")
    findings = read_json(root / "findings.json")
    if not isinstance(findings, dict):
        if (root / "findings.json").exists():
            report.error("findings.json", "is not valid JSON")
        findings = {}
    blockers = check_registers(folder, report)
    signal, by_status = "", {}
    if findings:
        check_licence(root, findings, report)
        by_status = check_rows(findings, report)
        signal = find_signal(findings, report)
        check_signal(signal, by_status, blockers, report)
        text = flat(findings.get("summary")) + "\n" + flat(findings.get("outcomes"))
        for fid, severity in blockers.items():
            if not mentions(text, fid):
                report.error("findings.json", f"open {severity} {fid} is not mentioned in summary or outcomes")
        titles = " ".join(str(o.get("title", "")) for o in findings.get("outcomes") or [] if isinstance(o, dict)).lower()
        for title in ("replication core", "analysis checks"):
            if title not in titles:
                report.error("findings.json", f"\"outcomes\" has no section \"{title.capitalize()}\" (Runbook Step 4b)")
        check_quotes(manuscript, findings, report)
    check_assessment(root, signal, blockers, report)
    check_email(root, signal, by_status, blockers, report)
    for name in (ASSESSMENT, EMAIL):
        if (root / name).exists():
            found = list(HUMAN_CLAIM_RE.finditer(read_text(root / name)))
            if found:
                report.warn(name, f"says that a person checked something, is that true? {sample(found)}")
    check_links(root, report)
    return report


def preflight(config: dict, env=os.environ) -> list[tuple[str, str, bool]]:
    """[(setting, result, ok), ...] without printing any value."""
    if not config:
        return [("config.json", "missing or empty, copy config.example.json", False)]
    out = [("config.json", "found", True)]
    for key, value in config.items():
        value = str(value or "").strip()
        if re.search(r"key|token|secret", key, re.IGNORECASE):
            is_set = bool(value or env.get(key.upper()))
            out.append((key, "set" if is_set else "not set", is_set))
        elif not value:
            out.append((key, "not set", False))
        elif re.match(r"^https?://", value):
            out.append((key, "set (address, not tested)", True))
        elif re.search(r"[\\/]|\.md$", value) and not re.search(r"\s-", value):
            exists = Path(value).exists() or (REPO_ROOT / value).exists()
            out.append((key, "found" if exists else "PATH DOES NOT EXIST", exists))
        else:
            out.append((key, "set", True))
    return out


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Test a result folder before it is published.")
    ap.add_argument("submission", nargs="?", help="submission ID, e.g. 031")
    ap.add_argument("--results", default=str(REPO_ROOT / "results"), help="folder with the result folders")
    ap.add_argument("--manuscript-xml", help="manuscript.xml outside the result folder, to compare quotes")
    ap.add_argument("--preflight", action="store_true", help="show which configured tools exist (never their values)")
    args = ap.parse_args(argv)

    if args.preflight:
        rows = preflight(_config.load())
        for key, result, _ in rows:
            print(f"  {key:<24}{result}")
        if all(ok for _, _, ok in rows):
            print("All settings are there.")
            return 0
        print("Rows that depend on a missing tool are NOT CHECKED. Name the reason and tell the editor.")
        return 1
    if not args.submission:
        ap.error("give a submission ID or use --preflight")

    xml = Path(args.manuscript_xml) if args.manuscript_xml else None
    report = check_release(args.submission, Path(args.results), xml=xml)
    print(f"Release check: {args.submission}")
    for title, items in (("ERRORS", report.errors), ("WARNINGS", report.warnings)):
        if items:
            print(f"\n{title} ({len(items)})")
            for item in items:
                print(f"  - {item}")
    if report.errors:
        print("\nNOT READY. Fix the errors and run the check again.")
        return 1
    print("\nNo errors. Look at the warnings and name the remaining ones in your final reply." if report.warnings
          else "\nNo errors and no warnings.")
    print("This does not show that the assessment is right.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
