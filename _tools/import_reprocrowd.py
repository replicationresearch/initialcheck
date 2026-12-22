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
as recorded ("Judged by AI" unless a person endorsed it); severities only
order the findings for the editor (see ``SEVERITY``). A result whose only
difference is its sign is a low-severity note, never a failure, when it is a
contrast (ReproCrowd notes that the code prints it the other way round, or the
result is described as "A vs B", a contrast or a difference). Any other
sign-only difference stays a failure.

Usage:
    python _tools/import_reprocrowd.py <reproduction-folder> results/<id>
        [--recreation <standalone recreation package>] [--no-reports]
"""
import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

CHECK_DIR = "ReproCrowd check"
SOURCE = "ReproCrowd reproducibility"

#: Severity of each kind of finding (P0-P3 as in REPRO_STANDARDS.md section 9;
#: NOTE = context for the editor, not a problem with the submission).
SEVERITY = {
    "verdict_failed": "P1",           # Computational verdict: did not reproduce
    "verdict_partial": "P2",          # Computational verdict: partially reproduced
    "verdict_reproduced": "NOTE",
    "verdict_not_assessed": "P2",     # no verdict, blocked, inconclusive, stale: the priority check is missing
    "script_failed": "P1",            # a required author script failed
    "result_failed": "P2",            # a reported result did not reproduce
    "rounding_tie": "P3",             # the output prints too few digits; only a boundary value rounds to the paper's
    "different_specification": "P2",  # code computes it differently from the paper
    "not_computed": "P3",             # the paper reports a value no script computes or prints
    "author_blocker": "P3",           # missing input, private data, licence, inaccessible output
    "not_checked": "NOTE",            # tool limits: no mapping, precision, figures awaiting a person
    "sign_convention": "NOTE",        # sign convention differs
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
AUTHOR_BLOCKERS = {"private_data", "license_restricted", "missing_input", "inaccessible_output"}
BLOCKER_LABEL = {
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
    "entrypoint_failed": "the script that produces it failed",
    "stale_or_invalid": "run records stale or invalid",
    "copied_from_workspace": "value copied from the workspace, not produced by the run",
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


def find_packages(sources):
    """Map track -> package folder from reproduction folders and/or package folders."""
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
    return found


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
#: ReproCrowd's note when the code prints a contrast the other way round from the paper.
REVERSED_NOTE = "prints this contrast the other way round"
CONTRAST_WORDS = re.compile(r"\bvs\b|\bversus\b|\bcontrasts?\b|\bdifferences?\b|\bcompared (?:with|to)\b|"
                            r"\brelative to\b|\bminus\b", re.I)


def is_contrast(row):
    """A result ReproCrowd or its description treats as a contrast between two groups or conditions."""
    row = row or {}
    return REVERSED_NOTE in str(row.get("note") or "") or bool(CONTRAST_WORDS.search(str(row.get("description") or "")))


def sign_convention(rows, failed_ids):
    """Failed contrasts explained by their direction: the value itself is negated, or the two bounds of an
    interval are negated and swapped (paper [a, b], code [-b, -a]). Bounds pair only with a nearby target.
    A sign-only difference in anything other than a contrast stays a failure."""
    contrasts = [t for t in failed_ids if is_contrast(rows.get(t))]
    soft = [t for t in contrasts if sign_only(rows.get(t))]
    rest = [t for t in contrasts if t not in soft]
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


class Register:
    def __init__(self):
        self.findings = []
        self.counters = {}

    def add(self, prefix, kind, category, title, detail, targets=None):
        n = self.counters.get(prefix, 0) + 1
        self.counters[prefix] = n
        finding = {"id": f"{prefix}-{n:03d}", "severity": SEVERITY[kind], "category": category,
                   "title": title, "status": "open", "detail": detail}
        if targets:
            finding["targets"] = list(targets)
        self.findings.append(finding)
        return finding


# ---------------------------------------------------------------- Computational

def map_computational(pkg, reg, checks):
    verdict = read_json(pkg / "verdict.json") if pkg else None
    if not verdict:
        why = "no Computational package" if not pkg else "the package has no verdict.json (the run did not finish)"
        reg.add("RC-C", "verdict_not_assessed", "Computational", "Computational check: not assessed",
                f"No Computational verdict was recorded: {why}. Run or finish the check (CHECK_RUNBOOK.md Step 3) "
                "or record the check as NOT CHECKED.")
        checks["computational"] = {"assessed": False, "summary": "Computational: not assessed (no verdict recorded)."}
        return
    comparison = read_json(pkg / "comparison.json") or {}
    rows = {r.get("target"): r for r in comparison.get("rows", []) if isinstance(r, dict)}
    claims = [c for c in verdict.get("claims", []) if isinstance(c, dict)]
    status = verdict.get("package_status") or "inconclusive"
    label = PACKAGE_LABEL.get(status, status)
    judged = verdict.get("judged_by") or "Judged by AI"
    counts = verdict.get("counts") or {}
    reproduced = counts.get("verified", 0) + counts.get("verified_within_rounding", 0)
    failed = counts.get("failed_verification", 0)
    checked = reproduced + failed
    unchecked = counts.get("unverifiable_blocked", 0) + counts.get("different_specification", 0)

    failed_claims = [c for c in claims if c.get("status") == "failed_verification"]
    sign_ids = set(sign_convention(rows, [c.get("target_id") for c in failed_claims]))
    sign_failed = [c for c in failed_claims if c.get("target_id") in sign_ids]
    unclear = [c for c in claims if c.get("blocker_code") == "contrast_direction_unclear"]
    soft = sign_failed + unclear
    hard = [c for c in failed_claims if c.get("target_id") not in sign_ids]

    if status in NOT_ASSESSED:
        kind = "verdict_not_assessed"
    elif status == "failed_reproduction":
        kind = "verdict_failed" if hard else "verdict_reproduced"
    elif status == "partial_reproduction":
        kind = "verdict_partial" if hard or verdict.get("failed_required_scripts") else "verdict_reproduced"
    else:
        kind = "verdict_reproduced"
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
    if sign_failed:
        detail.append(f"{plural(len(sign_failed), 'result')} counted as not reproduced "
                      f"{'differs' if len(sign_failed) == 1 else 'differ'} only in sign convention (the code prints "
                      "the contrast the other way round); they are listed as a note, not as failures.")
    if unclear:
        detail.append(f"{plural(len(unclear), 'result')} could not be checked because the contrast direction is "
                      "unclear (same size, sign not stated); listed with the sign-convention note.")
    provenance = verdict.get("provenance_counts") or {}
    changed = {k: v for k, v in provenance.items() if k != "unmodified_author_code" and v}
    if changed:
        detail.append("Results produced after changes to the authors' code (see the report's 'Code and changes'): "
                      + ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in sorted(changed.items())) + ".")
    reg.add("RC-C", kind, "Computational", "Computational: " + headline, "\n\n".join(detail))
    checks["computational"] = {
        "assessed": status not in NOT_ASSESSED, "package_status": status, "label": label, "judged_by": judged,
        "counts": counts, "sign_convention_only": len(sign_failed), "contrast_direction_unclear": len(unclear),
        "total_targets": verdict.get("total_targets"),
        "summary": f"Computational: {headline}" + (f" ({len(sign_failed)} of those {failed} only in sign convention)"
                                                   if sign_failed else "") + ".",
    }

    if verdict.get("failed_required_scripts") or verdict.get("run_complete") is False:
        reg.add("RC-C", "script_failed", "Computational / execution",
                f"{plural(verdict.get('failed_required_scripts') or 0, 'required script')} failed",
                f"Of {verdict.get('required_scripts', '?')} required scripts, "
                f"{verdict.get('failed_required_scripts', '?')} failed (run complete: {verdict.get('run_complete')}). "
                "Results produced by a failed script are left unchecked. The report's 'Execution evidence' "
                "names the script and its error.")
    if verdict.get("confined") is False:
        reg.add("RC-C", "unconfined", "Computational / environment", "Authors' code ran without an OS sandbox",
                "ReproCrowd ran the authors' code without OS isolation (on Windows there is no sandbox yet). "
                "The verdict is unaffected, but the run could read other files on the computer.")
    if verdict.get("claim_determinism_status") not in (None, "identical"):
        reg.add("RC-C", "unstable_rerun", "Computational / repeat run",
                f"Repeat run: {verdict['claim_determinism_status']}",
                "ReproCrowd runs the code twice. The two runs did not give identical results "
                f"({verdict['claim_determinism_status']}); see the report for the affected results "
                "(unseeded randomness or figures that change between runs).")

    def is_tie(c):
        text = f"{c.get('reason') or ''} {(rows.get(c.get('target_id')) or {}).get('note') or ''}".lower()
        return ROUNDING_TIE in text

    ties = [c for c in hard if is_tie(c)]
    if ties:
        ids = [c.get("target_id") for c in ties]
        reg.add("RC-C", "rounding_tie", "Computational / rounding",
                f"Check rounding: {plural(len(ties), 'result')} the code prints with too few digits",
                "The code prints these values with fewer digits than the paper. Each printed value may stand for a "
                "range, and only the boundary of that range rounds to the paper's value, so ReproCrowd counts them as "
                "not reproduced. A small point to clarify or fix: ask the authors to check the rounding or to print "
                "more digits.\n\n" + listing([result_line(t, rows.get(t)) for t in ids]), ids)

    for c in hard:
        if is_tie(c):
            continue
        tid = c.get("target_id")
        row = rows.get(tid)
        reason = (c.get("reason") or "").strip()
        if sign_only(row):
            reason = ("Only the sign differs from the paper, and the result is not described as a contrast, so the "
                      "direction may be wrong. " + reason).strip()
        reg.add("RC-C", "result_failed", "Computational / did not reproduce",
                f"Did not reproduce: {(row or {}).get('description') or tid}",
                result_line(tid, row) + ".\n\n" + reason, [tid])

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
        reg.add("RC-C", "different_specification", "Computational / different specification",
                f"Computed differently from the paper: {first_sentence(reason) or plural(len(cs), 'result')}",
                (reason + "\n\n" if reason else "")
                + ("\n".join(f"- {n}" for n in extra) + "\n\n" if extra else "")
                + listing([result_line(t, rows.get(t)) for t in ids]), ids)

    soft_ids = [c.get("target_id") for c in soft]
    flipped = [t for t, r in rows.items() if r.get("status") in ("match", "within")
               and REVERSED_NOTE in str(r.get("note") or "") and t not in soft_ids]
    if soft or flipped:
        parts = ["The code reports these contrasts the other way round from the paper (same size, opposite sign). "
                 "This is a labelling convention, not a failure; the authors may want to align the direction "
                 "with the text."]
        if soft:
            parts.append(listing([result_line(t, rows.get(t)) for t in soft_ids]))
        if flipped:
            parts.append(f"ReproCrowd also matched {plural(len(flipped), 'result')} after reading the code's contrast "
                         "the other way round: " + ", ".join(flipped) + ".")
        reg.add("RC-C", "sign_convention", "Computational / sign convention",
                f"Sign convention differs for {plural(len(soft) + len(flipped), 'result')}",
                "\n\n".join(parts), soft_ids + flipped)

    blocked = {}
    for c in claims:
        code = c.get("blocker_code")
        if c.get("status") == "unverifiable_blocked" and code and code != "contrast_direction_unclear":
            blocked.setdefault(code, []).append(c)
    for code, cs in blocked.items():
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
            kind = "author_blocker" if code in AUTHOR_BLOCKERS else "not_checked"
            category = "Computational / not checked"
            body = (f"ReproCrowd could not check these results: {BLOCKER_LABEL.get(code, code)}."
                    + ("" if kind == "author_blocker" else " This is a limit of the automated check, not a "
                       "problem with the submission.") + "\n\n" + listing([describe(t, rows.get(t)) for t in ids]))
        reg.add("RC-C", kind, category,
                f"Not checked ({BLOCKER_LABEL.get(code, code)}): {plural(len(ids), 'result')}", body, ids)


# ---------------------------------------------------------------- Descriptive

def map_descriptive(pkg, reg, checks):
    desc = read_json(pkg / "descriptive.json") if pkg else None
    if not desc:
        checks["descriptive"] = {"assessed": False, "summary": "Descriptive: not run."}
        reg.add("RC-D", "descriptive_summary", "Descriptive", "Descriptive check: not run",
                "No descriptive.json was recorded. Run it with `rc paper run <folder> --check descriptive`.")
        return
    counts = desc.get("counts") or {}
    analyses = [a for a in desc.get("reported_analyses", []) if isinstance(a, dict)]
    coverage = desc.get("coverage") or {}
    summary = first_sentence(desc.get("summary"), 300)
    detail = [summary, desc.get("advisory_notice") or "Advisory model assessment.",
              "Model: " + str((desc.get("provenance") or {}).get("model_used") or "not recorded") + "."]
    if coverage.get("complete") is False:
        detail.append("Coverage is incomplete (omitted scripts, paper sources or dropped items); see the report.")
    reg.add("RC-D", "descriptive_summary", "Descriptive", "Descriptive (advisory): " + summary, "\n\n".join(detail))
    checks["descriptive"] = {"assessed": bool(analyses), "counts": counts, "coverage_complete": coverage.get("complete"),
                             "summary": "Descriptive (advisory): " + summary}

    for sd in desc.get("shared_differences", []):
        dim = DIMENSION_LABEL.get(sd.get("dimension"), sd.get("dimension"))
        reg.add("RC-D", "descriptive_shared", f"Descriptive / {dim}",
                f"Paper and code differ ({dim}), affecting {plural(len(sd.get('affected_analyses') or []), 'analysis', 'analyses')}",
                f"Paper: {sd.get('paper_says', '')}\n\nCode: {sd.get('code_does', '')}\n\nAffected analyses: "
                + ", ".join(sd.get("affected_analyses") or []))
    for status, kind, title in (
            ("unclear", "descriptive_unclear", "Unclear whether the code matches the paper"),
            ("not_found_in_code", "descriptive_not_found", "Reported analyses not found in the code")):
        group = [a for a in analyses if a.get("status") == status]
        if group:
            reg.add("RC-D", kind, f"Descriptive / {status}", f"{title}: {plural(len(group), 'analysis', 'analyses')}",
                    listing([f"{a.get('id', '')} {a.get('title', '')}: {first_sentence(a.get('summary'), 300)}"
                             for a in group]))
    for a in analyses:
        if a.get("status") != "differs":
            continue
        dims = [d for d in a.get("dimensions", []) if isinstance(d, dict)]
        lines = [a.get("summary") or ""]
        for d in dims:
            if d.get("status") in ("differs", "unclear", "unverified"):
                lines.append(f"{DIMENSION_LABEL.get(d.get('dimension'), d.get('dimension'))} ({d.get('status')}): "
                             f"Paper: {d.get('paper_says', '')} Code: {d.get('code_does', '')}"
                             + (f" Note: {d['note']}" if d.get("note") else ""))
        dims_text = ", ".join(DIMENSION_LABEL.get(d, d) for d in a.get("differing_dimensions") or [])
        reg.add("RC-D", "descriptive_differs", "Descriptive / differs",
                f"Paper and code differ ({dims_text}): {a.get('title', '')}",
                f"{a.get('id', '')}. " + "\n\n".join(x for x in lines if x))
    for dc in desc.get("data_corrections", []):
        reg.add("RC-D", "data_correction", "Descriptive / data correction",
                "Data correction in the code that the paper does not describe: " + first_sentence(dc.get("description")),
                f"{dc.get('description', '')}\n\nQuestion for the authors: {dc.get('question', '')}\n\n"
                f"In the paper: {dc.get('paper_disclosure', '')}")
    extras = [c for c in desc.get("code_only", []) if isinstance(c, dict) and c.get("kind") in ("analysis", "variant")]
    if extras:
        reg.add("RC-D", "code_only", "Descriptive / unreported analyses",
                f"{plural(len(extras), 'analysis or variant', 'analyses or variants')} in the code that the paper does not report",
                listing([f"{c.get('id', '')} {c.get('title', '')}: {first_sentence(c.get('description'), 240)}"
                         for c in extras]))


# ---------------------------------------------------------------- Recreation

def outcome_text(attempt):
    o = attempt.get("outcome") or {}
    if not o or not attempt.get("frozen") and not o.get("run_status"):
        return None, "no run recorded"
    if o.get("run_status") != "succeeded":
        state = str(o.get("run_status") or "not recorded").replace("run_", "").replace("_", " ")
        return None, f"run {state}, no results"
    total, matched, within = o.get("total") or 0, o.get("matched") or 0, o.get("within") or 0
    text = f"{matched} of {total} matched"
    if within:
        text += f" ({within} more close, within 5 units of the last digit)"
    return (matched, total), text


def map_recreation(pkg, reg, checks):
    attempts = (read_json(pkg / "attempts.json") or {}).get("attempts") if pkg else None
    if not attempts:
        why = "no Recreation package" if not pkg else "no attempts.json (the recreation has not run)"
        reg.add("RC-R", "recreation_not_assessed", "Recreation", "Recreation: not assessed",
                f"No Recreation result was recorded: {why}.")
        checks["recreation"] = {"assessed": False, "summary": "Recreation: not assessed."}
        return
    comparison = read_json(pkg / "comparison.json") or {}
    first, last = attempts[0], attempts[-1]
    blinding = first.get("blinding_status") or "not_recorded"
    first_counts, first_text = outcome_text(first)
    last_counts, last_text = outcome_text(last)
    revisions = len(attempts) - 1
    headline = f"first attempt ({BLINDING_SHORT.get(blinding, blinding)}): {first_text}"
    if revisions:
        headline += f"; after {plural(revisions, 'informed revision')}: {last_text}"
    final = last_counts or (first_counts if not revisions else None)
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
    rows = [r for r in comparison.get("rows", []) if isinstance(r, dict)]
    misses = [r for r in rows if r.get("status") in ("deviation", "missing", "unparsable")]
    by_target = {r.get("target"): r for r in rows}
    soft_ids = set(sign_convention(by_target, [r.get("target") for r in misses if r.get("status") == "deviation"]))
    soft = [r for r in misses if r.get("target") in soft_ids]
    hard = [r for r in misses if r.get("target") not in soft_ids]
    if soft:
        detail.append(f"{plural(len(soft), 'result')} {'differs' if len(soft) == 1 else 'differ'} only in sign "
                      "convention (counted as not matching by "
                      "ReproCrowd; a labelling convention, not a failure).")
    if hard:
        detail.append("Not recovered in the latest run:\n" + listing([result_line(r.get("target"), r) for r in hard]))
    reg.add("RC-R", kind, "Recreation", "Recreation: " + headline, "\n\n".join(detail))
    checks["recreation"] = {
        "assessed": kind != "recreation_not_assessed", "blinding_status": blinding, "revisions": revisions,
        "first_attempt": first_text, "latest": last_text if revisions else first_text,
        "sign_convention_only": len(soft), "summary": "Recreation: " + headline + ".",
    }
    kinds = {"departure": "revision_departure", "ambiguity": "revision_ambiguity", "correction": "revision_correction"}
    titles = {"departure": "Recovering results needed a departure from the stated method",
              "ambiguity": "Methods leave a choice open",
              "correction": "Recreation corrected its own coding error"}
    for a in attempts[1:]:
        for ch in a.get("changes") or []:
            basis = ch.get("basis")
            if basis not in kinds:
                continue
            targets = ch.get("targets") or []
            reg.add("RC-R", kinds[basis], f"Recreation / revision {a.get('number')} ({basis})",
                    f"{titles[basis]}: {first_sentence(ch.get('note'))}",
                    f"Revision {a.get('number')}, basis '{basis}'"
                    + (f", {plural(len(targets), 'result')} affected" if targets else "") + f".\n\n{ch.get('note', '')}",
                    targets)


# ---------------------------------------------------------------- output

MAX_LINKED_BYTES = 10 * 1024 * 1024


def local_links(page):
    """Relative href/src targets of a report (no URLs, anchors or data URIs)."""
    links = re.findall(r'(?:href|src)="([^"#?]+)"', page)
    return sorted({l for l in links if not re.match(r"[a-z][a-z0-9+.-]*:", l, re.I) and not l.startswith("/")})


def copy_reports(packages, dest):
    """Copy each report and the package files it links to; return copied reports and links left dead."""
    copied, dead = [], []
    for track in ("original_code", "recreation"):
        pkg = packages.get(track)
        if not pkg or not (pkg / "report.html").is_file():
            continue
        (dest / track).mkdir(parents=True, exist_ok=True)
        page = (pkg / "report.html").read_text(encoding="utf-8")
        shutil.copyfile(pkg / "report.html", dest / track / "report.html")
        copied.append(f"{CHECK_DIR}/{track}/report.html")
        for link in local_links(page):
            if link.startswith("../"):
                continue  # the other report: checked below
            src = (pkg / link).resolve()
            if (not src.is_relative_to(pkg.resolve()) or not src.is_file()
                    or src.stat().st_size > MAX_LINKED_BYTES):
                dead.append(f"{track}/report.html -> {link}")
                continue
            (dest / track / link).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest / track / link)
    for track in ("original_code", "recreation"):
        other = "recreation" if track == "original_code" else "original_code"
        page = dest / track / "report.html"
        if page.is_file() and f"../{other}/report.html" in page.read_text(encoding="utf-8") \
                and not (dest / other / "report.html").is_file():
            dead.append(f"{track}/report.html -> ../{other}/report.html")
    return copied, dead


def update_summaries(out_dir, lines):
    path = out_dir / "summaries.json"
    data = read_json(path) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: expected an object of report -> one-line result")
    kept = []
    for key, line in lines.items():
        if not str(data.get(key) or "").strip():
            data[key] = line
        elif data[key] != line:
            kept.append(key)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return kept


def build_register(packages, package_name="", title=""):
    reg, checks = Register(), {}
    map_computational(packages.get("original_code"), reg, checks)
    map_descriptive(packages.get("original_code"), reg, checks)
    map_recreation(packages.get("recreation"), reg, checks)
    reg.findings.sort(key=lambda f: SEVERITY_ORDER.index(f["severity"]))
    counts = {s: sum(f["severity"] == s for f in reg.findings) for s in SEVERITY_ORDER}
    counts["total"] = len(reg.findings)
    dates = []
    for pkg in packages.values():
        basis = ((read_json(pkg / "verdict.json") or {}).get("basis") or {})
        if basis.get("created_at"):
            dates.append(basis["created_at"][:10])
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
        "checks": checks,
        "findings": reg.findings,
        "summary_counts": counts,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("source", help="reproduction folder (with paper.json) or a ReproCrowd package folder")
    ap.add_argument("out", help="the submission's result folder, results/<submission-id>")
    ap.add_argument("--recreation", help="a standalone Recreation package, if it is not in the reproduction folder")
    ap.add_argument("--title", default="", help="paper title for the register")
    ap.add_argument("--no-reports", action="store_true",
                    help="write the register and summaries only; do not copy the reports (they quote the "
                         "manuscript, which R2 requires to be a public preprint)")
    args = ap.parse_args(argv)

    sources = [args.source] + ([args.recreation] if args.recreation else [])
    packages = find_packages(sources)
    if not packages:
        raise SystemExit("No ReproCrowd package found.")
    out_dir = Path(args.out)
    if out_dir.name == CHECK_DIR:  # given the check folder itself: write beside it, not inside it
        out_dir = out_dir.parent
    dest = out_dir / CHECK_DIR
    dest.mkdir(parents=True, exist_ok=True)
    register = build_register(packages, Path(args.source).resolve().name, args.title)
    reports, dead = ([], []) if args.no_reports else copy_reports(packages, dest)
    register["reports"] = reports
    if dead:
        register["dead_links"] = dead
    (dest / "risk_register.json").write_text(json.dumps(register, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
    checks = register["checks"]
    lines = {}
    if f"{CHECK_DIR}/original_code/report.html" in reports:
        lines[f"{CHECK_DIR}/original_code/report.html"] = " ".join(
            checks[k]["summary"] for k in ("computational", "descriptive") if k in checks)
    if f"{CHECK_DIR}/recreation/report.html" in reports:
        lines[f"{CHECK_DIR}/recreation/report.html"] = checks["recreation"]["summary"]
    if lines:
        kept = update_summaries(out_dir, lines)
    else:
        kept = []
    c = register["summary_counts"]
    print(f"Wrote {dest / 'risk_register.json'}: " + ", ".join(f"{c[s]} {s}" for s in SEVERITY_ORDER)
          + f"; reports copied: {len(reports)}")
    for k in ("computational", "descriptive", "recreation"):
        if k in checks:
            print("  " + checks[k]["summary"])
    for link in register.get("dead_links", []):
        print(f"  warning: link not copied (missing, outside the package or over 10 MB): {link}")
    for key in kept:
        print(f"  note: summaries.json keeps its existing line for {key}; it differs from the headline above "
              "(clear it to take the new one after a re-run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
