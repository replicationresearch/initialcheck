"""Import a ReproCrowd reproduction into a submission's result folder.

ReproCrowd (https://github.com/forrtproject/reprocrowd-app) runs three checks on
a paper: Computational (the authors' own code), Descriptive (paper methods
against the authors' scripts, an advisory model assessment) and Recreation
(analysis rebuilt from the methods and data). A reproduction folder made with
``rc paper create`` (or the desktop app) holds ``paper.json``, the authors'-code
package ``original_code/`` (Computational and Descriptive) and ``recreation/``.

This script reads the recorded results and writes, into ``<out>/ReproCrowd check/``:

- ``original_code/report.html`` and ``recreation/report.html`` (copies; the
  two reports link to each other, so the folder names are kept), plus the
  Computational ``verdict.json`` and ``descriptive.json`` the report links to;
- ``risk_register.json`` in the house format (``findings`` with ``id``,
  ``severity``, ``category``, ``title``, ``status``, ``detail``), which
  ``annotate_manuscript.py`` picks up;

and adds one-line results for the two reports to ``<out>/summaries.json``
without overwriting lines an editor already wrote.

The mapping is deterministic. ReproCrowd's own verdict and counts are reported
as recorded ("Judged by AI" unless a person endorsed it). Severities follow
CHECK_RUNBOOK.md Step 4c (see ``SEVERITY`` and ``MAIN_SEVERITY``). That table
treats main results differently, and only a reader of the paper knows which
results are main, so name them with ``--main``. ``check_release.py`` asks for it.
ReproCrowd's list of main claims (``rc main-claims``) suggests them. The import shows
each claim with its results but does not apply the suggestion.

A result whose only difference is its sign is a low-severity note, never a
failure, when it is a contrast (the result is described as "A vs B", a contrast or a
difference). Any other sign-only difference stays a failure. So does a main
result, unless ReproCrowd itself noted the reversed contrast: for a main result
the direction is part of the finding.

A repeated import keeps closed findings and edits as long as ReproCrowd reports
the same thing (see ``carry_over``).

Usage:
    python _tools/import_reprocrowd.py <reproduction-folder> results/<id>
        [--main T001,T004 | --main none] [--recreation <standalone recreation package>]
        [--no-reports]
"""
import argparse
import datetime
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote

CHECK_DIR = "ReproCrowd check"
SOURCE = "ReproCrowd reproducibility"

#: Severity of each kind of finding (CHECK_RUNBOOK.md Step 4c; NOTE = context for
#: the editor, not a problem with the submission).
SEVERITY = {
    "verdict_failed": "P1",           # Computational verdict: did not reproduce
    "verdict_partial": "P2",          # Computational verdict: partially reproduced
    "verdict_rounding": "P3",         # partially reproduced, but every failure is a small rounding difference
    "verdict_reproduced": "NOTE",
    "verdict_not_assessed": "P2",     # no verdict, blocked, inconclusive, stale: the priority check is missing
    "script_failed": "P1",            # a required author script failed
    "result_failed": "P2",            # a reported result did not reproduce
    "last_digit": "P3",               # less than one unit of the last printed decimal away from the paper's value
    "rounding_tie": "P3",             # the output prints too few digits; only a boundary value rounds to the paper's
    "different_specification": "P2",  # code computes it differently from the paper
    "not_computed": "P3",             # the paper reports a value no script computes or prints
    "no_author_code": "P1",           # the deposit holds no author code at all
    "author_blocker": "P3",           # missing input, private data, licence, inaccessible output
    "entrypoint_failed": "P2",        # the script behind the result did not finish
    "unknown_blocker": "P2",          # a blocker this script does not know: a person has to look
    "not_checked": "NOTE",            # tool limits: no mapping, precision, figures awaiting a person
    "sign_convention": "NOTE",        # sign convention differs
    "direction_unclear": "NOTE",      # same size, opposite sign, and the paper does not say which way round
    "unstable_rerun": "P3",           # two runs of the same code gave different output
    "unconfined": "NOTE",             # ran without an OS sandbox (Windows)
    "recreation_all": "NOTE",
    "recreation_most": "P3",          # at least half of the results recovered after revisions
    "recreation_few": "P2",           # fewer than half recovered
    "recreation_not_assessed": "NOTE",
    "revision_departure": "P2",       # results needed a departure from a stated method
    "revision_ambiguity": "P3",       # the methods leave a choice open
    "revision_correction": "NOTE",    # the recreation fixed its own coding error
    "descriptive_summary": "NOTE",
    "descriptive_differs": "P2",
    "descriptive_shared": "P2",
    "descriptive_unclear": "P3",
    "descriptive_not_found": "P3",
    "data_correction": "P2",          # a data correction in the code that the paper does not describe
    "code_only": "P3",                # analyses or variants in the code that the paper does not report
}
#: The same kinds when they concern a main result (``--main``).
MAIN_SEVERITY = {
    "result_failed": "P1",            # a main result does not reproduce
    "not_computed": "P1",             # the code for a main result is missing
    "missing_data": "P0",             # the data for a main result are missing
    "entrypoint_failed": "P0",        # shipped code for a main result does not run
}
SEVERITY_ORDER = ["P0", "P1", "P2", "P3", "NOTE"]

PACKAGE_LABEL = {
    "reproduced_original": "Reproduced (unmodified author code)",
    "reproduced_with_technical_adaptations": "Reproduced (technical adaptations only)",
    "reproduced_with_translation": "Reproduced (translation of the authors' code)",
    "reproduced_with_approved_changes": "Reproduced (with changes that may affect results)",
    "reproduced_with_translation_and_approved_changes": "Reproduced (translation and changes that may affect results)",
    "partial_reproduction": "Partially reproduced",
    "failed_reproduction": "Did not reproduce",
    "blocked": "Blocked",
    "inconclusive": "Inconclusive",
    "stale_or_invalid": "Stale or invalid",
}
NOT_ASSESSED = {"blocked", "inconclusive", "stale_or_invalid"}
#: Blockers a person declares because the code cannot show the value.
AUTHOR_BLOCKERS = {"private_data", "license_restricted", "missing_input", "inaccessible_output", "artifact_missing"}
MISSING_DATA = {"missing_input", "private_data", "license_restricted"}
#: Limits of ReproCrowd or of the computer it ran on. Codes in none of these sets need a person.
TOOL_LIMITS = {"no_mapping", "extraction_failed", "insufficient_precision", "unresolved_outcome", "bound_in_output",
               "incomplete_table_extraction", "figure_pending_visual", "stale_or_invalid", "copied_from_workspace",
               "unsupported_language", "missing_runtime", "missing_dependency", "isolation_unavailable",
               "rds_requires_sandbox", "unverified_extraction", "missing", "unparsable", "provenance_unknown",
               "not_run", "not_configured", "no_enabled_entrypoint"}
#: Why ReproCrowd's extraction of a value from the output failed: limits of the check as well.
EXTRACTION_LIMITS = {"ambiguous_match", "artifact_hash_mismatch", "artifact_too_large", "extraction_interrupted",
                     "extraction_timeout", "invalid_artifact", "invalid_artifact_path", "invalid_extracted_value",
                     "invalid_figure", "invalid_predicate_operand", "invalid_selector", "missing_match"}
TOOL_LIMITS |= EXTRACTION_LIMITS
BLOCKER_LABEL = {
    "no_author_code": "the deposit has no author code",
    "unsupported_language": "language not supported by ReproCrowd",
    "missing_runtime": "software not installed on this computer",
    "missing_dependency": "a package could not be installed",
    "isolation_unavailable": "no OS sandbox available",
    "rds_requires_sandbox": "R data file needs an OS sandbox",
    "unverified_extraction": "value in the paper not verified",
    "not_computed_by_code": "not computed by the authors' code",
    "private_data": "needs private data",
    "license_restricted": "restricted by a licence",
    "missing_input": "needs an input that is not shared",
    "inaccessible_output": "output not accessible",
    "no_mapping": "no mapping to the code's output",
    "extraction_failed": "value could not be read from the output",
    "insufficient_precision": "output printed too few digits to decide",
    "unresolved_outcome": "output does not single out one answer",
    "bound_in_output": "output gives only a bound",
    "incomplete_table_extraction": "table could not be read in full",
    "figure_pending_visual": "figure awaiting a person's visual check",
    "contrast_direction_unclear": "contrast direction unclear",
    "entrypoint_failed": "the script that produces it did not finish",
    "stale_or_invalid": "run records stale or invalid",
    "copied_from_workspace": "value copied from the workspace, not produced by the run",
    "artifact_missing": "the code did not write an expected output file",
    "missing": "no value found in the output",
    "unparsable": "the output could not be read as a value",
    "provenance_unknown": "unknown which script produced it",
    "not_run": "the code was not run",
    "not_configured": "the code was not set up in ReproCrowd",
    "no_enabled_entrypoint": "no script was enabled to run",
    **{code: f"value could not be read from the output: {code.replace('_', ' ')}" for code in sorted(EXTRACTION_LIMITS)},
}
BLINDING_LABEL = {
    "blinded": "blinded",
    "partial": "partly blinded (a hidden or short value was visible to the agent)",
    "unverified": "blinding unverified (no OS file mask, e.g. on Windows)",
    "not_blinded": "not blinded",
    "not_recorded": "blinding not recorded",
}
BLINDING_SHORT = {"blinded": "blinded", "partial": "partly blinded", "unverified": "blinding unverified",
                  "not_blinded": "not blinded", "not_recorded": "blinding not recorded"}
DIMENSION_LABEL = {"parameter_model": "parameters/model"}


# ---------------------------------------------------------------- reading

def read_json(path):
    path = Path(path)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        raise SystemExit(f"Cannot read {path}: {exc}")


def track_of(pkg):
    meta = read_json(pkg / "datapackage.json") or {}
    track = (meta.get("reprocrowd") or {}).get("track")
    if track:
        return track
    if (pkg / "original_code.json").is_file():
        return "original_code"
    if (pkg / "attempts.json").is_file() or (pkg / "analysis_plan.json").is_file():
        return "recreation"
    return None


def find_packages(sources, recreation=None):
    """Map track -> package folder from reproduction folders and/or package folders.
    ``recreation`` is a standalone Recreation package and replaces the one in the reproduction folder."""
    found = {}
    for src in sources:
        src = Path(src)
        paper = read_json(src / "paper.json")
        if paper:
            for track, rel in (paper.get("packages") or {}).items():
                if rel and (src / rel).is_dir():
                    found.setdefault(track, src / rel)
            continue
        track = track_of(src)
        if not track:
            raise SystemExit(f"{src}: neither a reproduction folder (paper.json) nor a ReproCrowd package")
        found.setdefault(track, src)
    if recreation:
        if track_of(Path(recreation)) != "recreation":
            raise SystemExit(f"--recreation: {recreation} is not a Recreation package")
        found["recreation"] = Path(recreation)
    return found


def stale_parts(pkg):
    """What ReproCrowd marks as out of date: sections withdrawn from the report, and "results" if inputs or code
    changed after the run. Interpretations and descriptive checks of older results stay on disk."""
    page = pkg / "report.html"
    parts = set(re.findall(r'<section id="([^"]+)" class="ai stale"',
                           page.read_text(encoding="utf-8"))) if page.is_file() else set()
    evidence = read_json(pkg / "evidence" / "execution.json") or {}
    if evidence.get("stale") or evidence.get("added_since_run") or evidence.get("results_match_run") is False:
        parts.add("results")
    return parts


def main_claims(pkg):
    """The paper's main claims as the report lists them (ReproCrowd's ``main-claims``), with the IDs of the results that
    directly support each: [(quote, [IDs])]. None if the report has no such list or marks it as outdated."""
    page = pkg / "report.html" if pkg else None
    if not page or not page.is_file():
        return None
    section = re.search(r'<section id="main-claims">(.*?)</section>', page.read_text(encoding="utf-8"), re.S)
    if not section or "have changed since the claims were found" in section[1]:
        return None
    claims = []
    for block in section[1].split('<div class="ep claim">')[1:]:
        quote = re.search(r"<q>(.*?)</q>", block, re.S)
        direct = re.search(r"Directly supported by</b></p><ul>(.*?)</ul>", block, re.S)
        ids = re.findall(r'href="#target-(T\d+)"', direct[1]) if direct else []
        claims.append((html.unescape(re.sub(r"<[^>]+>", "", quote[1])).strip() if quote else "", sorted(set(ids))))
    return claims or None


def engine_version(packages):
    for pkg in packages.values():
        written = ((read_json(pkg / "datapackage.json") or {}).get("reprocrowd") or {}).get("written_by") or {}
        if written.get("version"):
            return f"{written.get('name') or 'ReproCrowd'} {written['version']}"
    return "ReproCrowd"


# ---------------------------------------------------------------- numbers

NUM = r"[-−–]?(?:\d+\.?\d*|\.\d+)(?:[eE][-−–+]?\d+)?"


def to_float(text):
    try:
        return float(text.replace("−", "-").replace("–", "-"))
    except (AttributeError, ValueError):
        return None


def half_unit(text):
    """Half a unit in the last printed digit of a number as written."""
    t = text.replace("−", "-").replace("–", "-").lstrip("-+")
    mant, _, exp = t.lower().partition("e")
    decimals = len(mant.partition(".")[2])
    return 0.5 * 10 ** (-decimals) * 10 ** (int(exp) if exp else 0)


def compared_value(row, claim):
    """The value the comparison used (in the paper's direction) and its uncertainty."""
    text = str((row or {}).get("reproduced_text") or "")
    m = re.match(rf"\s*({NUM})\s*(?:\(\s*({NUM})\s*\))?", text)
    interval = re.search(rf"known to lie in \[\s*({NUM})\s*,\s*({NUM})\s*\]", text)
    if m:
        value = to_float(m.group(2) or m.group(1))
        spread = 0.0
        if interval:
            lo, hi = to_float(interval.group(1)), to_float(interval.group(2))
            if lo is not None and hi is not None:
                spread = abs(hi - lo) / 2
        return value, spread
    return to_float(str((claim or {}).get("observed_raw") or "")), 0.0


def negated_match(expected_row, value_row, claim=None):
    """True if the value compared for value_row, negated, equals expected_row's reported number."""
    expected = str((expected_row or {}).get("expected_text") or "").strip()
    if not re.fullmatch(NUM, expected):
        return False
    e = to_float(expected)
    v, spread = compared_value(value_row, claim)
    if e is None or v is None or e == 0 or v == 0 or (e > 0) == (v > 0):
        return False
    return abs(abs(v) - abs(e)) <= half_unit(expected) + spread + 1e-12


def sign_only(row, claim=None):
    """True if the result differs from the paper only in its sign."""
    return negated_match(row, row, claim)


def target_number(tid):
    m = re.search(r"(\d+)$", str(tid or ""))
    return int(m.group(1)) if m else None


#: ReproCrowd's reason when a value printed to fewer digits could match only at a rounding boundary.
ROUNDING_TIE = "differs at the precision the output prints"


def read_from_heading(pkg):
    """Results mapped to row 0 of a CSV/TSV file by column name: row 0 is the heading, so the row count is off by one."""
    mappings = (read_json(pkg / "original_code.json") or {}).get("mappings") or []
    return sorted(m.get("target_id") for m in mappings if isinstance(m, dict) and m.get("kind") in ("csv_cell", "tsv_cell")
                  and (m.get("selector") or {}).get("row") == 0 and isinstance(m["selector"].get("col"), str)
                  and m.get("target_id"))


def last_digit(row, claim):
    """True if the code's value is less than one unit of the paper's last printed decimal away, as when a value was cut
    off instead of rounded or a limit ("< 1.71" for 1.7103) was rounded. Whole numbers never count: 19 is not 20."""
    paper = re.fullmatch(r"\s*[<>≤≥=]*\s*([-−]?\d*\.(\d+))\s*%?\s*", str((row or {}).get("expected_text") or ""))
    try:
        code = float(str(claim.get("observed_raw")).strip().rstrip("%"))
    except ValueError:
        return False
    if not paper:
        return False
    return abs(code - float(paper.group(1).replace("−", "-"))) < 10 ** -len(paper.group(2)) * (1 - 1e-6)


#: ReproCrowd's note when the code prints a contrast the other way round from the paper.
REVERSED_NOTE = "prints this contrast the other way round"
CONTRAST_WORDS = re.compile(r"\bvs\b|\bversus\b|\bcontrasts?\b|\bdifferences?\b|\bcompared (?:with|to)\b|"
                            r"\brelative to\b|\bminus\b", re.I)


BOUND_WORDS = re.compile(r"\b(?:lower|upper|bounds?|limits?|ci|intervals?)\b", re.I)


def is_contrast(row):
    """A result described as a contrast between two groups or conditions."""
    return bool(CONTRAST_WORDS.search(str((row or {}).get("description") or "")))


def noted_reversed(row, claim=None):
    """ReproCrowd recorded that the code prints this contrast the other way round. It turned the value into the
    paper's direction before it compared the two, so a sign that still differs is a real difference."""
    return REVERSED_NOTE in f"{(row or {}).get('note') or ''} {(claim or {}).get('reason') or ''}"


def sign_convention(rows, failed_ids):
    """Failed contrasts explained by their direction: the value itself is negated, or the two bounds of an
    interval are negated and swapped (paper [a, b], code [-b, -a]). Bounds pair only with a nearby bound.
    A sign-only difference in anything other than a contrast stays a failure."""
    contrasts = [t for t in failed_ids if is_contrast(rows.get(t)) and not noted_reversed(rows.get(t))]
    soft = [t for t in contrasts if sign_only(rows.get(t))]
    rest = [t for t in contrasts if t not in soft and BOUND_WORDS.search(str(rows[t].get("description")))]
    for a in rest:
        if a in soft:
            continue
        for b in rest:
            na, nb = target_number(a), target_number(b)
            if (b == a or b in soft or na is None or nb is None or abs(na - nb) > 2):
                continue
            if negated_match(rows.get(a), rows.get(b)) and negated_match(rows.get(b), rows.get(a)):
                soft += [a, b]
                break
    return [t for t in failed_ids if t in soft]


# ---------------------------------------------------------------- helpers

def first_sentence(text, limit=140):
    text = " ".join(str(text or "").split())
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    s = m.group(1) if m else text
    return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"


def describe(tid, row):
    desc = (row or {}).get("description") or ""
    return f"{tid} ({desc})" if desc else tid


def result_line(tid, row):
    row = row or {}
    line = describe(tid, row)
    if row.get("expected_text") is not None:
        line += f": paper {row['expected_text']}"
        rep = str(row.get("reproduced_text") or "").split(";")[0].strip()
        same = re.fullmatch(r"(\S+)\s+\((\S+)\)", rep)
        if same and same.group(1) == same.group(2):
            rep = same.group(1)
        if rep:
            line += f", ReproCrowd {rep}"
    return line


def listing(lines, limit=25):
    shown = lines[:limit]
    more = len(lines) - len(shown)
    return "\n".join(f"- {x}" for x in shown) + (f"\n- … and {more} more (see the report)" if more > 0 else "")


def plural(n, word, words=None):
    return f"{n} {word if n == 1 else (words or word + 's')}"


def stable_number(text):
    """Four digits from a text, for items that ReproCrowd gives no ID."""
    return f"{int(hashlib.sha256(str(text).encode()).hexdigest(), 16) % 10000:04d}"


def source_hash(finding):
    """Changes when ReproCrowd reports something else, not when an editor edits the entry."""
    parts = [finding.get(k) for k in ("severity", "title", "detail", "targets")]
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:16]


class Register:
    """Findings with IDs made from what they are about, so that an ID never moves to another finding."""

    def __init__(self, version=""):
        self.findings = []
        self.version = version  # "2" for a v2/ folder: IDs must differ between versions

    def add(self, prefix, key, kind, category, title, detail, targets=None, main=False):
        severity = MAIN_SEVERITY.get(kind, SEVERITY.get(kind)) if main else SEVERITY[kind]
        fid = f"{prefix.replace('RC', 'RC' + self.version, 1)}-{re.sub(r'[^A-Z0-9]+', '-', str(key).upper()).strip('-')}"
        used = {f["id"] for f in self.findings}
        n, base = 1, fid
        while fid in used:
            n += 1
            fid = f"{base}-{n}"
        finding = {"id": fid, "severity": severity, "category": category,
                   "title": title, "status": "open", "detail": detail}
        if targets:
            finding["targets"] = list(targets)
        if main:
            finding["main_result"] = True
        finding["source_hash"] = source_hash(finding)
        self.findings.append(finding)
        return finding


CLOSURE = ("status", "resolved_on", "resolved_by", "resolution")


def carry_over(old, new):
    """Merge the findings of an earlier import into the new ones; return (findings, notes).

    - ReproCrowd reports the same: the old entry stays as it is, with its closure and edits.
    - ReproCrowd reports something else under the same ID: the new entry is open, and
      an earlier closure moves to ``earlier``.
    - ReproCrowd no longer reports it: the entry stays, marked ``not_in_latest_import``.
      Step 4c forbids deleting it, and only a person or agent who looked may close it.
      Open NOTEs that nobody edited are context, not findings, and are dropped.
    - Entries without ``source_hash`` were written by hand and stay.
    """
    merged, notes = [], []
    before = {f.get("id"): f for f in old if isinstance(f, dict)}
    for f in new:
        prior = before.pop(f["id"], None)
        if prior and prior.get("source_hash") == f["source_hash"]:
            prior.pop("not_in_latest_import", None)
            merged.append(prior)
            continue
        if prior:
            earlier = list(prior.get("earlier") or [])
            if str(prior.get("status") or "open").lower() != "open":
                earlier.append({k: prior[k] for k in ("title", "severity", *CLOSURE) if k in prior})
                notes.append(f"{f['id']} was {prior['status']} and is open again: ReproCrowd's result changed")
            elif prior.get("source_hash") != source_hash(prior):
                notes.append(f"{f['id']} was edited by hand and is replaced: ReproCrowd's result changed")
            if earlier:
                f["earlier"] = earlier
        merged.append(f)
    for fid, prior in before.items():
        is_open = str(prior.get("status") or "open").lower() == "open"
        if prior.get("source_hash"):
            if is_open and prior.get("severity") == "NOTE" and prior["source_hash"] == source_hash(prior):
                continue
            prior["not_in_latest_import"] = True
            if is_open:
                notes.append(f"{fid} is no longer reported. Check why, then close it with a reason (Step 4c)")
        merged.append(prior)
    return merged, notes


# ---------------------------------------------------------------- Computational

def map_computational(pkg, reg, checks, main=None):
    main_ids = set(main or [])
    verdict = read_json(pkg / "verdict.json") if pkg else None
    if not verdict:
        why = "no Computational package" if not pkg else "the package has no verdict.json (the run did not finish)"
        reg.add("RC-C", "001", "verdict_not_assessed", "Computational", "Computational check: not assessed",
                f"No Computational verdict was recorded: {why}. Run or finish the check (CHECK_RUNBOOK.md Step 3) "
                "or record the check as NOT CHECKED.")
        checks["computational"] = {"assessed": False, "summary": "Computational: not assessed (no verdict recorded)."}
        return
    comparison = read_json(pkg / "comparison.json") or {}
    rows = {r.get("target"): r for r in comparison.get("rows", []) if isinstance(r, dict)}
    claims = [c for c in verdict.get("claims", []) if isinstance(c, dict)]
    unknown = sorted(main_ids - {c.get("target_id") for c in claims})
    if unknown:
        raise SystemExit(f"--main: {', '.join(unknown)} not among the results of this package "
                         "(use the IDs in the report, e.g. T001)")
    misread = read_from_heading(pkg)
    if misread:
        raise SystemExit(f"{plural(len(misread), 'result')} ({', '.join(misread[:5])}{', ...' if len(misread) > 5 else ''}) "
                         "read from the heading row of an output table. ReproCrowd's assistant probably counted rows "
                         "without the heading, so other results come from the wrong row too and the verdict is not "
                         "usable. Give the Computational check a second pass (CHECK_RUNBOOK.md Step 3) and import again.")
    status = verdict.get("package_status") or "inconclusive"
    label = PACKAGE_LABEL.get(status, status)
    judged = verdict.get("judged_by") or "Judged by AI"
    counts = verdict.get("counts") or {}
    reproduced = counts.get("verified", 0) + counts.get("verified_within_rounding", 0)
    failed = counts.get("failed_verification", 0)
    checked = reproduced + failed
    unchecked = counts.get("unverifiable_blocked", 0) + counts.get("different_specification", 0)

    failed_claims = [c for c in claims if c.get("status") == "failed_verification"]
    reversed_ids = {c.get("target_id") for c in claims if noted_reversed(rows.get(c.get("target_id")), c)}
    sign_ids = set(sign_convention(rows, [c.get("target_id") for c in failed_claims
                                          if c.get("target_id") not in reversed_ids]))
    sign_ids -= main_ids  # for a main result the wording alone does not excuse a reversed direction
    sign_failed = [c for c in failed_claims if c.get("target_id") in sign_ids]
    unclear = [c for c in claims if c.get("blocker_code") == "contrast_direction_unclear"]
    hard = [c for c in failed_claims if c.get("target_id") not in sign_ids]

    def is_tie(c):
        text = f"{c.get('reason') or ''} {(rows.get(c.get('target_id')) or {}).get('note') or ''}".lower()
        return ROUNDING_TIE in text

    ties = [c for c in hard if is_tie(c)]
    near = [c for c in hard if not is_tie(c) and c.get("target_id") not in main_ids
            and last_digit(rows.get(c.get("target_id")), c)]

    if status in NOT_ASSESSED:
        kind = "verdict_not_assessed"
    elif status == "failed_reproduction":
        # Once the main results are named, their own findings carry the P1.
        kind = ("verdict_partial" if main is not None else "verdict_failed") if hard else "verdict_reproduced"
    elif status == "partial_reproduction":
        if verdict.get("failed_required_scripts") or len(hard) > len(ties) + len(near):
            kind = "verdict_partial"
        else:
            kind = "verdict_rounding" if hard else "verdict_reproduced"
    else:
        kind = "verdict_reproduced"
    total = verdict.get("total_targets") or len(claims)
    main_unchecked = sorted(c.get("target_id") for c in claims if c.get("target_id") in main_ids
                            and c.get("status") in ("unverifiable_blocked", "different_specification"))
    no_main = main is not None and not main_ids  # --main none: the selected results miss the main ones
    if kind in ("verdict_reproduced", "verdict_rounding") and (no_main or main_unchecked):
        kind = "verdict_partial"
    headline = (f"{label} ({judged}): {reproduced} of {checked} checked results reproduced, "
                f"{failed} did not, {unchecked} not checked")
    detail = [f"ReproCrowd's Computational verdict ({verdict.get('policy', 'reprocrowd-verdict')}): "
              f"{label}. {verdict.get('reason', '')}".strip(),
              f"{judged}: the verdict rests on model-made decisions (mappings, repairs, blockers) that a person "
              "has not reviewed, unless it says Judged by a person.",
              f"Results: {verdict.get('total_targets', len(claims))} selected; "
              f"{counts.get('verified', 0)} reproduced exactly, {counts.get('verified_within_rounding', 0)} within "
              f"rounding, {failed} did not reproduce, {counts.get('different_specification', 0)} computed to a "
              f"different specification, {counts.get('unverifiable_blocked', 0)} could not be checked."]
    if total and checked < total:
        detail.append(f"{checked} of {total} selected results were checked, so the verdict covers a part of the paper.")
    if verdict.get("run_complete") is False:
        detail.append("The run did not complete, so results of the steps that did not finish are unchecked.")
    if "results" in stale_parts(pkg):
        detail.append("ReproCrowd marks this run as out of date: inputs, code or results changed after it. "
                      "Run the check again.")
    if no_main:
        detail.append("No main result of the paper is among the selected results, so the verdict says nothing about them.")
    if main_unchecked:
        detail.append(f"Main results that were not checked: {', '.join(main_unchecked)}.")
    if sign_failed:
        detail.append(f"{plural(len(sign_failed), 'result')} counted as not reproduced "
                      f"{'differs' if len(sign_failed) == 1 else 'differ'} only in sign convention (the code prints "
                      "the contrast the other way round); they are listed as a note, not as failures.")
    if unclear:
        detail.append(f"{plural(len(unclear), 'result')} could not be checked because the contrast direction is "
                      "unclear (same size, opposite sign, and the paper does not state the direction).")
    provenance = verdict.get("provenance_counts") or {}
    changed = {k: v for k, v in provenance.items() if k != "unmodified_author_code" and v}
    if changed:
        detail.append("Results produced after changes to the authors' code (see the report's 'Code and changes'): "
                      + ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in sorted(changed.items())) + ".")
    reg.add("RC-C", "001", kind, "Computational", "Computational: " + headline, "\n\n".join(detail))
    checks["computational"] = {
        "assessed": status not in NOT_ASSESSED, "package_status": status, "label": label, "judged_by": judged,
        "counts": counts, "sign_convention_only": len(sign_failed), "contrast_direction_unclear": len(unclear),
        "total_targets": verdict.get("total_targets"), "main_results_not_checked": main_unchecked,
        "summary": f"Computational: {headline}" + (f" ({len(sign_failed)} of those {failed} only in sign convention)"
                                                   if sign_failed else "") + ".",
    }

    if verdict.get("failed_required_scripts"):
        entrypoints = (read_json(pkg / "evidence" / "execution.json") or {}).get("entrypoints") or []
        errors = [f"{Path(str(e.get('path'))).name}: {e.get('error') or e.get('status')}" for e in entrypoints
                  if isinstance(e, dict) and e.get("status") not in (None, "succeeded")]
        reg.add("RC-C", "002", "entrypoint_failed" if main is not None else "script_failed", "Computational / execution",
                f"{plural(verdict.get('failed_required_scripts') or 0, 'required script')} failed",
                f"Of {verdict.get('required_scripts', '?')} required scripts, "
                f"{verdict.get('failed_required_scripts', '?')} failed (run complete: {verdict.get('run_complete')}). "
                "Results produced by a failed script are left unchecked. The cause can be the authors' code or this "
                "run, e.g. an R package that was missing here: read the error before you ask the authors, and give "
                "ReproCrowd a second pass (CHECK_RUNBOOK.md Step 3)."
                + ("\n\n" + listing(errors) if errors else ""))
    if verdict.get("confined") is False:
        reg.add("RC-C", "003", "unconfined", "Computational / environment", "Authors' code ran without an OS sandbox",
                "ReproCrowd ran the authors' code without OS isolation (on Windows there is no sandbox yet). "
                "The verdict is unaffected, but the run could read other files on the computer.")
    if verdict.get("claim_determinism_status") not in (None, "identical"):
        reg.add("RC-C", "004", "unstable_rerun", "Computational / repeat run",
                f"Repeat run: {verdict['claim_determinism_status']}",
                "ReproCrowd runs the code twice. The two runs did not give identical results "
                f"({verdict['claim_determinism_status']}); see the report for the affected results "
                "(unseeded randomness or figures that change between runs).")

    if ties:
        ids = [c.get("target_id") for c in ties]
        reg.add("RC-C", "005", "rounding_tie", "Computational / rounding",
                f"Check rounding: {plural(len(ties), 'result')} the code prints with too few digits",
                "The code prints these values with fewer digits than the paper. Each printed value may stand for a "
                "range, and only the boundary of that range rounds to the paper's value, so ReproCrowd counts them as "
                "not reproduced. A small point to clarify or fix: ask the authors to check the rounding or to print "
                "more digits.\n\n" + listing([result_line(t, rows.get(t)) for t in ids]), ids)

    if near:
        ids = [c.get("target_id") for c in near]
        reg.add("RC-C", "008", "last_digit", "Computational / rounding",
                f"Check rounding: {plural(len(near), 'result')} less than one unit of the last digit off",
                "The code's value is less than one unit of the paper's last printed digit away. It may have been cut off "
                "instead of rounded, or a limit such as '< 1.71' rounded. ReproCrowd counts these results as not "
                "reproduced.\n\n" + listing([result_line(t, rows.get(t)) for t in ids]), ids)

    for c in hard:
        if is_tie(c) or c in near:
            continue
        tid = c.get("target_id")
        row = rows.get(tid)
        reason = (c.get("reason") or "").strip()
        if sign_only(row) and tid in reversed_ids:
            reason = ("Only the sign differs from the paper. ReproCrowd already compared the value in the paper's "
                      "direction, because the code prints this contrast the other way round. So the sign in the paper "
                      "or ReproCrowd's reading of the direction may be wrong. " + reason).strip()
        elif sign_only(row):
            why = ("this is a main result" if tid in main_ids and is_contrast(row)
                   else "the result is not described as a contrast")
            reason = (f"Only the sign differs from the paper, and {why}, so the "
                      "direction may be wrong. " + reason).strip()
        reg.add("RC-C", tid, "result_failed", "Computational / did not reproduce",
                f"Did not reproduce: {(row or {}).get('description') or tid}",
                result_line(tid, row) + ".\n\n" + reason, [tid], main=tid in main_ids)

    # One finding per distinct reason; "Same as T103: ..." joins T103's finding.
    groups, group_of = {}, {}
    for c in claims:
        if c.get("status") != "different_specification":
            continue
        reason = re.sub(r"^Computed differently from the paper:\s*", "", (c.get("reason") or "").strip())
        same = re.match(r"Same as (T\d+)\b", reason)
        key = group_of.get(same.group(1)) if same else None
        key = key or reason
        groups.setdefault(key, []).append(c)
        group_of[c.get("target_id")] = key
    for reason, cs in groups.items():
        ids = [c.get("target_id") for c in cs]
        notes = [re.sub(r"^Computed differently from the paper:\s*", "", (c.get("reason") or "").strip())
                 for c in cs]
        extra = [n for n in dict.fromkeys(notes[1:]) if n and n != reason]
        reg.add("RC-C", f"SPEC-{ids[0]}", "different_specification", "Computational / different specification",
                f"Computed differently from the paper: {first_sentence(reason) or plural(len(cs), 'result')}",
                (reason + "\n\n" if reason else "")
                + ("\n".join(f"- {n}" for n in extra) + "\n\n" if extra else "")
                + listing([result_line(t, rows.get(t)) for t in ids]), ids)

    soft_ids = [c.get("target_id") for c in sign_failed]
    flipped = [t for t, r in rows.items() if r.get("status") in ("match", "rounding_match", "within")
               and t in reversed_ids and t not in {c.get("target_id") for c in failed_claims}]
    if soft_ids or flipped:
        parts = ["The code reports these contrasts the other way round from the paper (same size, opposite sign). "
                 "This is a labelling convention, not a failure; the authors may want to align the direction "
                 "with the text."]
        if soft_ids:
            parts.append(listing([result_line(t, rows.get(t)) for t in soft_ids]))
        if flipped:
            parts.append(f"ReproCrowd also matched {plural(len(flipped), 'result')} after reading the code's contrast "
                         "the other way round: " + ", ".join(flipped) + ".")
        reg.add("RC-C", "006", "sign_convention", "Computational / sign convention",
                f"Sign convention differs for {plural(len(soft_ids) + len(flipped), 'result')}",
                "\n\n".join(parts), soft_ids + flipped)
    if unclear:
        ids = [c.get("target_id") for c in unclear]
        reg.add("RC-C", "007", "direction_unclear", "Computational / contrast direction",
                f"Check the contrast direction of {plural(len(ids), 'result')}",
                "The code gives the same size with the opposite sign, and the paper does not state the direction. "
                "ReproCrowd left these results unchecked. Check how the contrast is coded: it can be a labelling "
                "convention or a wrong sign.\n\n" + listing([result_line(t, rows.get(t)) for t in ids]), ids)

    blocked = {}
    for c in claims:
        code = c.get("blocker_code")
        if c.get("status") == "unverifiable_blocked" and code and code != "contrast_direction_unclear":
            blocked.setdefault((code, c.get("target_id") in main_ids), []).append(c)
    for (code, is_main), cs in blocked.items():
        ids = [c.get("target_id") for c in cs]
        if code == "not_computed_by_code":
            kind, category = "not_computed", "Computational / not computed by code"
            reasons = []
            for c in cs:
                r = (c.get("reason") or "").partition(":")[2].strip() or c.get("reason") or ""
                if r and r not in reasons:
                    reasons.append(r)
            body = ("The paper reports these values, but no shared script computes or prints them "
                    "(ReproCrowd's assistant; check before asking the authors).\n\n"
                    + "\n".join(f"- {r}" for r in reasons) + "\n\n" + listing([describe(t, rows.get(t)) for t in ids]))
        else:
            category = "Computational / not checked"
            body = f"ReproCrowd could not check these results: {BLOCKER_LABEL.get(code, code)}."
            if code == "no_author_code":
                kind = code
                body += (" Check that the deposit really has no code and that all of it was added to ReproCrowd. If "
                         "the data are missing too, treat both as one P0 (Step 4c).")
            elif code == "entrypoint_failed":
                kind = code
                body += (" Read the error in the report's 'Execution evidence': the cause can be the authors' code or "
                         "this run (a time limit, or missing software).")
            elif is_main and code in MISSING_DATA:
                kind = "missing_data"
                body += (" This concerns a main result. For restricted data, lower it to P3 if the reason is documented "
                         "and a synthetic dataset or an access route exists (Step 4c).")
            elif code in AUTHOR_BLOCKERS:
                kind = "author_blocker"
            elif code in TOOL_LIMITS:
                kind = "not_checked"
                body += " This is a limit of the automated check, not a problem with the submission."
            else:
                kind = "unknown_blocker"
                body += " This import does not know the reason, so a person has to look at it."
            body += "\n\n" + listing([describe(t, rows.get(t)) for t in ids])
        reg.add("RC-C", f"BLOCKED-{ids[0]}", kind, category,
                f"Not checked ({BLOCKER_LABEL.get(code, code)}): {plural(len(ids), 'result')}", body, ids, main=is_main)


# ---------------------------------------------------------------- Descriptive

def map_descriptive(pkg, reg, checks):
    desc = read_json(pkg / "descriptive.json") if pkg else None
    if desc and "descriptive-reproducibility" in stale_parts(pkg):
        checks["descriptive"] = {"assessed": False, "summary": "Descriptive: out of date, run it again."}
        reg.add("RC-D", "001", "descriptive_summary", "Descriptive", "Descriptive check: out of date",
                "Paper, code or results changed after the check, so ReproCrowd withdrew it from the report. "
                "Run it again with `rc paper run <folder> --check descriptive`.")
        return
    if not desc:
        checks["descriptive"] = {"assessed": False, "summary": "Descriptive: not run."}
        reg.add("RC-D", "001", "descriptive_summary", "Descriptive", "Descriptive check: not run",
                "No descriptive.json was recorded. Run it with `rc paper run <folder> --check descriptive`.")
        return
    counts = desc.get("counts") or {}
    analyses = [a for a in desc.get("reported_analyses", []) if isinstance(a, dict)]
    coverage = desc.get("coverage") or {}
    provenance = desc.get("provenance") or {}
    summary = first_sentence(desc.get("summary"), 300)
    if summary.startswith("Only verified findings"):  # ReproCrowd dropped unverified findings, and its counts with them
        words = {"consistent": "consistent with the code", "differs": "different", "not_found_in_code": "not found in the code",
                 "unclear": "unclear"}
        parts = [f"{counts[k]} {word}" for k, word in words.items() if counts.get(k)]
        summary = (f"{plural(len(analyses), 'reported analysis', 'reported analyses')}: {', '.join(parts)}. "
                   "Findings that ReproCrowd could not verify are left out.")
    detail = [summary, desc.get("advisory_notice") or "Advisory model assessment.",
              "Model: " + str(provenance.get("model_used") or provenance.get("model") or "not recorded") + "."]
    if coverage.get("complete") is False:
        detail.append("Coverage is incomplete (omitted scripts, paper sources or dropped items); see the report.")
    reg.add("RC-D", "001", "descriptive_summary", "Descriptive", "Descriptive (advisory): " + summary, "\n\n".join(detail))
    checks["descriptive"] = {"assessed": bool(analyses), "counts": counts, "coverage_complete": coverage.get("complete"),
                             "summary": "Descriptive (advisory): " + summary}

    shared = [sd for sd in desc.get("shared_differences", []) if isinstance(sd, dict)]
    for sd in shared:
        dim = DIMENSION_LABEL.get(sd.get("dimension"), sd.get("dimension"))
        reg.add("RC-D", f"SHARED-{sd.get('id') or stable_number(sd.get('code_does'))}", "descriptive_shared", f"Descriptive / {dim}",
                f"Paper and code differ ({dim}), affecting {plural(len(sd.get('affected_analyses') or []), 'analysis', 'analyses')}",
                f"Paper: {sd.get('paper_says', '')}\n\nCode: {sd.get('code_does', '')}\n\nAffected analyses: "
                + ", ".join(sd.get("affected_analyses") or []))
    for key, status, kind, title in (
            ("002", "unclear", "descriptive_unclear", "Unclear whether the code matches the paper"),
            ("003", "not_found_in_code", "descriptive_not_found", "Reported analyses not found in the code")):
        group = [a for a in analyses if a.get("status") == status]
        if group:
            reg.add("RC-D", key, kind, f"Descriptive / {status}", f"{title}: {plural(len(group), 'analysis', 'analyses')}",
                    listing([f"{a.get('id', '')} {a.get('title', '')}: {first_sentence(a.get('summary'), 300)}"
                             for a in group]))
    for a in analyses:
        if a.get("status") != "differs":
            continue
        dims = [d for d in a.get("dimensions", []) if isinstance(d, dict)]
        in_shared = a.get("shared_dimensions") or any(a.get("id") in (sd.get("affected_analyses") or []) for sd in shared)
        if in_shared and not any(d.get("status") == "differs" for d in dims):
            continue  # since schema 1.7: differs only through a shared difference, which is listed above
        lines = [a.get("summary") or ""]
        for d in dims:
            if d.get("status") in ("differs", "unclear", "unverified"):
                lines.append(f"{DIMENSION_LABEL.get(d.get('dimension'), d.get('dimension'))} ({d.get('status')}): "
                             f"Paper: {d.get('paper_says', '')} Code: {d.get('code_does', '')}"
                             + (f" Note: {d['note']}" if d.get("note") else ""))
        differing = [d.get("dimension") for d in dims if d.get("status") == "differs"] or a.get("differing_dimensions") or []
        dims_text = ", ".join(DIMENSION_LABEL.get(d, d) for d in dict.fromkeys(differing))
        reg.add("RC-D", a.get("id") or stable_number(a.get("title")), "descriptive_differs", "Descriptive / differs",
                f"Paper and code differ ({dims_text}): {a.get('title', '')}",
                f"{a.get('id', '')}. " + "\n\n".join(x for x in lines if x))
    for dc in desc.get("data_corrections", []):
        reg.add("RC-D", f"DATA-{stable_number(dc.get('description'))}", "data_correction", "Descriptive / data correction",
                "Data correction in the code that the paper does not describe: " + first_sentence(dc.get("description")),
                f"{dc.get('description', '')}\n\nQuestion for the authors: {dc.get('question', '')}\n\n"
                f"In the paper: {dc.get('paper_disclosure', '')}")
    extras = [c for c in desc.get("code_only", []) if isinstance(c, dict) and c.get("kind") in ("analysis", "variant")]
    if extras:
        reg.add("RC-D", "004", "code_only", "Descriptive / unreported analyses",
                f"{plural(len(extras), 'analysis or variant', 'analyses or variants')} in the code that the paper does not report",
                listing([f"{c.get('id', '')} {c.get('title', '')}: {first_sentence(c.get('description'), 240)}"
                         for c in extras]))


# ---------------------------------------------------------------- Recreation

#: Close to the paper's value but no match ("within" in results of ReproCrowd versions before the pinned one).
CLOSE = ("partial", "within")


def outcome_text(attempt):
    o = attempt.get("outcome") or {}
    if not o or not attempt.get("frozen") and not o.get("run_status"):
        return None, "no run recorded"
    if o.get("run_status") != "succeeded":
        state = str(o.get("run_status") or "not recorded").replace("run_", "").replace("_", " ")
        return None, f"run {state}, no results"
    total, matched, statuses = o.get("total") or 0, o.get("matched") or 0, o.get("statuses") or {}
    if total and not statuses:  # a run whose results were not compared did not score 0
        return None, "run succeeded, but no comparison was recorded"
    text = f"{matched} of {total} matched"
    close = sum(s in CLOSE for s in statuses.values())
    if close:
        text += f" ({close} more close, but not matching)"
    return (matched, total), text


def map_recreation(pkg, reg, checks):
    attempts = (read_json(pkg / "attempts.json") or {}).get("attempts") if pkg else None
    if not attempts:
        why = "no Recreation package" if not pkg else "no attempts.json (the recreation has not run)"
        reg.add("RC-R", "001", "recreation_not_assessed", "Recreation", "Recreation: not assessed",
                f"No Recreation result was recorded: {why}.")
        checks["recreation"] = {"assessed": False, "summary": "Recreation: not assessed."}
        return
    comparison = read_json(pkg / "comparison.json") or {}
    finished = [a for a in attempts if a.get("outcome")]
    first, last = attempts[0], (finished or attempts)[-1]
    blinding = first.get("blinding_status") or "not_recorded"
    first_counts, first_text = outcome_text(first)
    last_counts, last_text = outcome_text(last)
    revisions = sum(a is not first for a in finished)
    pending = sum(a is not first for a in attempts) - revisions
    headline = f"first attempt ({BLINDING_SHORT.get(blinding, blinding)}): {first_text}"
    if revisions:
        headline += f"; after {plural(revisions, 'informed revision')}: {last_text}"
    # A failed revision takes nothing away from the last attempt that gave results.
    final = next((c for c, _ in map(outcome_text, reversed(finished)) if c), None)
    if not final or not final[1]:
        kind = "recreation_not_assessed"
    elif final[0] == final[1]:
        kind = "recreation_all"
    elif final[0] * 2 >= final[1]:
        kind = "recreation_most"
    else:
        kind = "recreation_few"
    detail = [
        "Recreation rebuilds the analysis from the paper's methods and the shared data, without the authors' "
        "code. The first attempt is written blind (the reported results are hidden); informed revisions then see the comparison "
        "and must give a reason for each change. The question is whether a consistent, justifiable reading of the "
        "methods yields the reported results.",
        f"First attempt: {BLINDING_LABEL.get(blinding, blinding)}; {first_text}.",
    ]
    if revisions:
        detail.append(f"Latest of {plural(revisions, 'informed revision')}: {last_text}.")
    if final and not last_counts:
        detail.append(f"The last attempt that gave results matched {final[0]} of {final[1]}.")
    if pending:
        detail.append(f"{plural(pending, 'further revision')} had no result yet at the time of the import.")
    if "results" in stale_parts(pkg):
        detail.append("ReproCrowd marks this run as out of date: inputs, code or results changed after it. "
                      "Run the check again.")
    rows = [r for r in comparison.get("rows", []) if isinstance(r, dict)]
    misses = [r for r in rows if r.get("status") in ("deviation", "missing", "unparsable")]
    close = [r for r in rows if r.get("status") in CLOSE]
    by_target = {r.get("target"): r for r in rows}
    soft_ids = set(sign_convention(by_target, [r.get("target") for r in misses if r.get("status") == "deviation"]))
    soft = [r for r in misses if r.get("target") in soft_ids]
    hard = [r for r in misses if r.get("target") not in soft_ids]
    if soft:
        detail.append(f"{plural(len(soft), 'result')} {'differs' if len(soft) == 1 else 'differ'} only in sign "
                      "convention (counted as not matching by "
                      "ReproCrowd; a labelling convention, not a failure).")
    if hard:
        detail.append("Not recovered in the latest comparison:\n"
                      + listing([result_line(r.get("target"), r) for r in hard]))
    if close:
        detail.append("Close, but not matching:\n" + listing([result_line(r.get("target"), r) for r in close]))
    reg.add("RC-R", "001", kind, "Recreation", "Recreation: " + headline, "\n\n".join(detail))
    checks["recreation"] = {
        "assessed": kind != "recreation_not_assessed", "blinding_status": blinding, "revisions": revisions,
        "first_attempt": first_text, "latest": last_text if revisions else first_text,
        "sign_convention_only": len(soft), "summary": "Recreation: " + headline + ".",
    }
    kinds = {"departure": "revision_departure", "ambiguity": "revision_ambiguity", "correction": "revision_correction"}
    titles = {"departure": "Recovering results needed a departure from the stated method",
              "ambiguity": "Methods leave a choice open",
              "correction": "Recreation corrected its own coding error"}
    for a in (a for a in finished if a is not first):
        for n, ch in enumerate(a.get("changes") or [], 1):
            basis = ch.get("basis")
            if basis not in kinds:
                continue
            targets = ch.get("targets") or []
            reg.add("RC-R", f"REV{a.get('number')}-{n}", kinds[basis], f"Recreation / revision {a.get('number')} ({basis})",
                    f"{titles[basis]}: {first_sentence(ch.get('note'))}",
                    f"Revision {a.get('number')}, basis '{basis}'"
                    + (f", {plural(len(targets), 'result')} affected" if targets else "") + f".\n\n{ch.get('note', '')}",
                    targets)


# ---------------------------------------------------------------- output

MAX_LINKED_BYTES = 10 * 1024 * 1024
#: Files a report may bring along. Everything in results/ is public, so run logs, prompts,
#: paper passages, PDFs of the paper and data stay in the reproduction folder.
PUBLIC_FILES = re.compile(r"(?:verdict|descriptive|evidence/execution)\.json"
                          r"|outputs/figures/[^/]+\.(?:png|jpe?g|svg|gif|webp|pdf)|ports/.+\.(?:r|rmd|qmd|py)", re.I)


def local_links(page):
    """Relative href/src targets of a report (no URLs, anchors or data URIs)."""
    links = re.findall(r'(?:href|src)="([^"#?]+)"', page)
    return sorted({l for l in links if not re.match(r"[a-z][a-z0-9+.-]*:", l, re.I) and not l.startswith("/")})


def remove_copies(dest, copied):
    """Delete what the last import copied, so that no file of an older run stays public."""
    for name in copied or []:
        path = (dest / str(name)).resolve()
        if path.is_relative_to(dest.resolve()) and path.is_file():
            path.unlink()


def may_share_code(pkg):
    """Translated or repaired author scripts may be published only if the deposit's licence allows it."""
    bundle = (read_json(pkg / "original_code.json") or {}).get("source_bundle") or {}
    return (bundle.get("license_info") or {}).get("redistribution_allowed") == "yes"


def copy_reports(packages, dest):
    """Copy each report and the public files it links to; return reports, all copied files and dead links."""
    reports, copied, dead = [], [], []
    for track in ("original_code", "recreation"):
        pkg = packages.get(track)
        if not pkg or not (pkg / "report.html").is_file():
            continue
        (dest / track).mkdir(parents=True, exist_ok=True)
        page = (pkg / "report.html").read_text(encoding="utf-8")
        shutil.copyfile(pkg / "report.html", dest / track / "report.html")
        reports.append(f"{CHECK_DIR}/{track}/report.html")
        copied.append(f"{track}/report.html")
        for link in local_links(page):
            if link.startswith("../"):
                continue  # the other report: checked below
            name = unquote(link)
            src = (pkg / name).resolve()
            inside = src.is_relative_to(pkg.resolve()) and src.is_file()
            port = inside and src.relative_to(pkg.resolve()).parts[0] == "ports"
            if (not inside or port and not may_share_code(pkg) or not PUBLIC_FILES.fullmatch(src.relative_to(pkg.resolve()).as_posix())
                    or src.stat().st_size > MAX_LINKED_BYTES):
                dead.append(f"{track}/report.html -> {link}")
                continue
            target = dest / track / src.relative_to(pkg.resolve())
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target)
            copied.append(target.relative_to(dest).as_posix())
    for track in ("original_code", "recreation"):
        other = "recreation" if track == "original_code" else "original_code"
        page = dest / track / "report.html"
        if page.is_file() and f"../{other}/report.html" in page.read_text(encoding="utf-8") \
                and not (dest / other / "report.html").is_file():
            dead.append(f"{track}/report.html -> ../{other}/report.html")
    return reports, copied, dead


def update_summaries(out_dir, lines, generated=None):
    """Write the one-line results. Lines of the last import (``generated``) are replaced or, without a report,
    removed. Lines that an editor wrote stay; their names are returned."""
    path = out_dir / "summaries.json"
    data = read_json(path) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: expected an object of report -> one-line result")
    before, kept = dict(data), []
    for key, line in (generated or {}).items():
        if data.get(key) == line and key not in lines:
            del data[key]
    for key, line in lines.items():
        if not str(data.get(key) or "").strip() or data[key] == (generated or {}).get(key):
            data[key] = line
        elif data[key] != line:
            kept.append(key)
    if data != before:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return kept


def build_register(packages, package_name="", title="", main=None, version="", previous=None):
    reg, checks = Register(version), {}
    map_computational(packages.get("original_code"), reg, checks, main)
    map_descriptive(packages.get("original_code"), reg, checks)
    map_recreation(packages.get("recreation"), reg, checks)
    claims = main_claims(packages.get("original_code"))
    findings, notes = carry_over((previous or {}).get("findings") or [], reg.findings)
    findings.sort(key=lambda f: SEVERITY_ORDER.index(f["severity"]) if f.get("severity") in SEVERITY_ORDER else 0)
    counts = {s: sum(f.get("severity") == s for f in findings) for s in SEVERITY_ORDER}
    counts["total"] = len(findings)
    dates = []
    for pkg in packages.values():
        basis = ((read_json(pkg / "verdict.json") or {}).get("basis") or {})
        run = (read_json(pkg / "evidence" / "execution.json") or {}).get("run") or {}
        if basis.get("created_at") or run.get("created_at"):
            dates.append((basis.get("created_at") or run["created_at"])[:10])
    verdict = read_json(packages["original_code"] / "verdict.json") if packages.get("original_code") else None
    return {
        "package": package_name,
        "title": title,
        "audit_date": max(dates) if dates else datetime.date.today().isoformat(),
        "engine": engine_version(packages),
        "source": SOURCE,
        "judged_by": (verdict or {}).get("judged_by") or "Judged by AI",
        "rules": "ReproCrowd verdict, comparison, attempts and descriptive policies as recorded in each file; "
                 "severities from _tools/import_reprocrowd.py",
        "main_results": main,
        "main_results_suggested": None if claims is None else sorted({t for _, ids in claims for t in ids}),
        "checks": checks,
        "findings": findings,
        "summary_counts": counts,
    }, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("source", help="reproduction folder (with paper.json) or a ReproCrowd package folder")
    ap.add_argument("out", help="the submission's result folder, results/<submission-id>")
    ap.add_argument("--main", help="the main results of the paper as IDs from the report, e.g. T001,T004, or \"none\" if "
                                   "no main result is among the selected ones (default: as in the last import)")
    ap.add_argument("--recreation", help="a standalone Recreation package, used instead of the one in the "
                                         "reproduction folder")
    ap.add_argument("--title", default="", help="paper title for the register")
    ap.add_argument("--no-reports", action="store_true",
                    help="write the register only, without reports and summaries (the reports quote the "
                         "manuscript, which R2 requires to be a public preprint)")
    args = ap.parse_args(argv)

    packages = find_packages([args.source], args.recreation)
    if not packages:
        raise SystemExit("No ReproCrowd package found.")
    out_dir = Path(args.out)
    if out_dir.name == CHECK_DIR:  # given the check folder itself: write beside it, not inside it
        out_dir = out_dir.parent
    dest = out_dir / CHECK_DIR
    dest.mkdir(parents=True, exist_ok=True)
    previous = read_json(dest / "risk_register.json") or {}
    if args.main is None:
        main_results = previous.get("main_results")
    else:
        main_results = [] if args.main.strip().lower() == "none" else sorted(set(re.findall(r"[^,\s]+", args.main)))
    version = re.fullmatch(r"v(\d+)", out_dir.resolve().name, re.I)
    register, notes = build_register(packages, Path(args.source).resolve().name, args.title, main_results,
                                     version.group(1) if version else "", previous)
    remove_copies(dest, previous.get("copied_files"))
    reports, copied, dead = ([], [], []) if args.no_reports else copy_reports(packages, dest)
    register["reports"] = reports
    register["copied_files"] = copied
    if dead:
        register["dead_links"] = dead
    checks = register["checks"]
    lines = {}
    if f"{CHECK_DIR}/original_code/report.html" in reports:
        lines[f"{CHECK_DIR}/original_code/report.html"] = " ".join(
            checks[k]["summary"] for k in ("computational", "descriptive") if k in checks)
    if f"{CHECK_DIR}/recreation/report.html" in reports:
        lines[f"{CHECK_DIR}/recreation/report.html"] = checks["recreation"]["summary"]
    kept = update_summaries(out_dir, lines, previous.get("generated_summaries"))
    register["generated_summaries"] = lines
    (dest / "risk_register.json").write_text(json.dumps(register, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
    c = register["summary_counts"]
    print(f"Wrote {dest / 'risk_register.json'}: " + ", ".join(f"{c[s]} {s}" for s in SEVERITY_ORDER)
          + f"; reports copied: {len(reports)}")
    for k in ("computational", "descriptive", "recreation"):
        if k in checks:
            print("  " + checks[k]["summary"])
    for link in register.get("dead_links", []):
        print(f"  warning: link not copied (missing, over 10 MB, or not to be published): {link}")
    for track, pkg in packages.items():
        if stale := stale_parts(pkg):
            print(f"  warning: {track} is out of date ({', '.join(sorted(stale))}). Run it again before you use the results")
    for note in notes:
        print(f"  note: {note}")
    if main_results is None and checks.get("computational", {}).get("package_status"):
        print("  to do: name the main results with --main (or --main none), so that Step 4c can be applied")
    suggested = register["main_results_suggested"]
    if suggested is not None and suggested != main_results:
        print(f"  ReproCrowd's main claims suggest --main {','.join(suggested) or 'none'}; check them against the paper:")
        for quote, ids in main_claims(packages.get("original_code")) or []:
            print(f"    {', '.join(ids) or 'no result supports this directly'}: {quote}")
    for key in kept:
        print(f"  note: summaries.json keeps its existing line for {key}; it differs from the headline above "
              "(clear it to take the new one)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
