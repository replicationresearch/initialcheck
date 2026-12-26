"""Reusable driver for the R2 initial-editorial checks.

Runs, in one command:
  * metacheck   — either LOCALLY (R package, via the pipeline) or on the REMOTE
                  metacheck server (--metacheck-server URL, e.g.
                  https://metacheckserve.metacheck.src.surf-hosted.nl)
  * ChetaMeck   — the Python reimplementation
  * plagiarism  — licence-free text-overlap check (online, plus optional
                  local PDF comparison)
  * regcheck    — automatic preregistration detection + comparison via the
                  RegCheck.app HTTP API v1 (requires regcheck_api_key in
                  config.json or REGCHECK_API_KEY; skipped gracefully if unset)

Configuration:
  Machine-specific paths (the metacheck source directory, the Python/R
  executables, the ReproCrowd `rc` command, and optional regcheck_api_key) live in
  `config.json` at the repo root (copy `config.example.json`). This script only
  needs `metacheck_dir`; the other paths are used by the other tools and the
  runbook. You can also set the R2_METACHECK_DIR environment variable instead.

Usage (run with the metacheck .venv Python):
    python run_checks.py <manuscript.pdf|docx|html> <outdir>
        [--metacheck-server https://metacheckserve.metacheck.src.surf-hosted.nl]
        [--engines metacheck,chetameck,plagiarism,regcheck]
        [--offline]                     # refuse any network-dependent run
        [--plag-mailto <email>]         # API email for OpenAlex polite pool
        [--plag-library <folder>]       # folder of local PDFs/DOCX to compare
        [--plag-extra file1,file2]      # extra local files to compare
        [--prereg <url|file|id>]        # explicit preregistration for RegCheck.app
        [--no-regcheck]                 # skip automatic RegCheck.app submission

Example:
    <venv-python> run_checks.py <path>/manuscript.pdf <outdir> \
        --metacheck-server https://metacheckserve.metacheck.src.surf-hosted.nl \
        --plag-mailto "you@example.org" --plag-library "C:\\PDFs"

About the plagiarism inputs (ask your host for these):
  * --plag-mailto  is the API e-mail used by OpenAlex's "polite pool" (no key
                   needed, just an address). It is OPTIONAL but recommended.
  * --plag-library is a folder of local PDFs/DOCX (e.g. a Zotero storage
                   folder, theses, preprints) the manuscript is compared
                   against. OPTIONAL. Without it the check runs online only
                   (open full texts in Europe PMC + OpenAlex).
If either is not given, the check still runs (online only) and the report says
so; ask your host if you want the local comparison / polite pool.
"""
import sys, os, json, argparse
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from urls import redact_urls
from filter_ref_consistency import filter_report, filter_summary, update_count
import _config

ENGINES = ("metacheck", "chetameck", "plagiarism", "regcheck")


def load_pipeline():
    source = os.environ.get("R2_METACHECK_DIR") or _config.get("metacheck_dir")
    if not source or not Path(source).is_dir():
        raise ValueError("Set metacheck_dir in config.json or R2_METACHECK_DIR to the pipeline directory")
    if source not in sys.path:
        sys.path.insert(0, source)
    import pipeline
    import config
    return pipeline, config


SERVER_DEFAULT = "https://metacheckserve.metacheck.src.surf-hosted.nl"


def pick_grobid(pipeline, config, log):
    """Return the first reachable GROBID server (fallback list)."""
    for s in config.PUBLIC_GROBID_SERVERS:
        ok, _ = pipeline.check_grobid(s["url"])
        log(f"GROBID {s['id']}: {'OK' if ok else 'DOWN'}")
        if ok:
            return s["url"]
    raise RuntimeError("No reachable GROBID server found. Check network / add one.")


def submit_metacheck_server(server, manuscript, outdir, crossref=True):
    """POST the manuscript to the remote metacheck server and save the HTML report."""
    if Path(manuscript).suffix.lower() != ".pdf":
        raise ValueError("Hosted MetaCheck requires a PDF")
    import requests
    name = os.path.basename(manuscript)
    with open(manuscript, "rb") as f:
        r = requests.post(f"{server}/api/report",
                          files={"file": (name, f, "application/pdf")},
                          params={"crossref": "true" if crossref else "false"},
                          timeout=900)
    if r.status_code != 200 or not r.text.strip():
        raise RuntimeError(f"MetaCheck report unavailable (HTTP {r.status_code})")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "metacheck_server_report.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(r.text)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("manuscript")
    ap.add_argument("outdir")
    ap.add_argument("--grobid", default=None)
    ap.add_argument("--metacheck-server", default=None,
                    help=f"remote metacheck server URL (default none; e.g. {SERVER_DEFAULT}). "
                         "If set, the R metacheck check runs there instead of locally.")
    ap.add_argument("--engines", default=",".join(ENGINES))
    ap.add_argument("--offline", action="store_true", help="Refuse network use (no offline pipeline available)")
    ap.add_argument("--ref-engine", default="metacheck",
                    choices=["metacheck", "chetameck"],
                    help="engine for the reference-consistency check: 'metacheck' "
                         "(the official Python port; default) or 'chetameck' "
                         "(the AI-generated reimplementation). 'metacheck' is run "
                         "when the `metacheck` package is installed; otherwise the "
                         "script falls back to the filtered ChetaMeck report.")
    ap.add_argument("--plag-mailto", default=None, help="API email for OpenAlex polite pool")
    ap.add_argument("--plag-library", default=None, help="folder of local PDFs/DOCX to compare")
    ap.add_argument("--plag-extra", default=None, help="comma-separated extra local files")
    ap.add_argument("--prereg", action="append", default=None,
                    help="explicit preregistration URL, file, or clinical trial ID for "
                         "RegCheck.app (repeatable; auto-detected if omitted)")
    ap.add_argument("--no-regcheck", action="store_true",
                    help="skip automatic RegCheck.app comparison")
    ap.add_argument("--regcheck-api-key", default=None,
                    help="RegCheck.app API key (defaults to REGCHECK_API_KEY or config.json)")
    ap.add_argument("--regcheck-url", default=None,
                    help="RegCheck.app base URL (default https://regcheck.app)")
    ap.add_argument("--regcheck-dimension-set", default=None,
                    help="RegCheck.app dimension set (psychology, clinical, economics, preclinical)")
    ap.add_argument("--regcheck-client", default=None,
                    help="Optional LLM provider override on RegCheck.app (openai, claude, deepseek, qwen)")
    ap.add_argument("--regcheck-visibility", default=None,
                    help="RegCheck.app report visibility (private or public)")
    ap.add_argument("--regcheck-max", type=int, default=1,
                    help="Max auto-detected preregistrations to submit to RegCheck.app (default 1; 0 = all)")
    ap.add_argument("--regcheck-outdir", default=None,
                    help="Dedicated output folder for RegCheck report & JSON (defaults to sibling 'regcheck/' when outdir is 'metacheck_run', else '<outdir>/regcheck')")
    args = ap.parse_args(argv)
    engines = list(dict.fromkeys(e.strip() for e in args.engines.split(",") if e.strip()))
    if not engines or set(engines).difference(ENGINES):
        ap.error("Select one or more engines from " + ", ".join(ENGINES))
    if args.no_regcheck:
        engines = [e for e in engines if e != "regcheck"]
    if not engines:
        ap.error("No engines selected after --no-regcheck")
    if args.offline:
        ap.error("--offline cannot run these checks without network access. No checks were started.")
    if not Path(args.manuscript).is_file():
        ap.error("Manuscript file not found")
    if args.regcheck_max < 0:
        ap.error("--regcheck-max must be non-negative")
    hosted = args.metacheck_server and "metacheck" in engines
    if hosted and Path(args.manuscript).suffix.lower() != ".pdf":
        ap.error("Hosted MetaCheck requires a PDF")
    try:
        _config.load()
    except ValueError as exc:
        ap.error(str(exc))
    return run(args, engines, bool(hosted))


def _snapshot(directory):
    return {p.name: (p.stat().st_mtime_ns, p.stat().st_size)
            for p in directory.iterdir() if p.is_file()} if directory.is_dir() else {}


def _fresh(path, before):
    if not path.is_file():
        return False
    stat = path.stat()
    return stat.st_size > 0 and before.get(path.name) != (stat.st_mtime_ns, stat.st_size)


def _filter_cheta(report, result, entry):
    original = report.read_text(encoding="utf-8")
    filtered, removed, kept = filter_report(original)
    if not removed:
        return
    details = filter_summary(removed, kept)
    for source in (entry, result):
        data = source.get("report_json") or {}
        if source is result and data.get("engine") != "chetameck":
            continue
        for row in data.get("summary", []):
            if row.get("module") == "ref_consistency":
                row["summary_text"] = update_count(row["summary_text"], len(kept))
                row["filter"] = details
    entry["reference_filter"] = details
    report.write_text(filtered, encoding="utf-8")


def _local_checks(args, local, directory, before, manifest, log):
    pipeline, config = load_pipeline()
    options = None
    if "plagiarism" in local:
        options = {
            "mailto": args.plag_mailto,
            "library_dir": args.plag_library,
            "extra_files": [x.strip() for x in (args.plag_extra or "").split(",") if x.strip()],
        }
    result = pipeline.run_pipeline(
        args.manuscript, grobid_url=args.grobid or pick_grobid(pipeline, config, log),
        engines=local, modules=pipeline.module_list(include_online=True),
        outdir=args.outdir, include_online=True, plag_options=options,
        on_step=lambda n, s, m: log(f"STEP {n}: {s} - {m}"), on_log=log,
    )
    if not isinstance(result, dict):
        raise ValueError("Invalid pipeline result")
    outcomes = manifest["outcomes"]
    for field in [result, *(result.get("steps") or []), *(result.get("reports") or [])]:
        if not isinstance(field, dict):
            continue
        for key in ("error", "message"):
            if isinstance(field.get(key), str):
                field[key] = redact_urls(field[key])
    entries = {item["engine"]: item for item in result.get("reports") or []}
    for engine in local:
        item = entries.get(engine, {})
        data = item.get("report_json") or {}
        name = item.get("report_path") or item.get("report_file") or data.get("report_file")
        if (item.get("error") or data.get("error") or item.get("status") != "done"
                or data.get("status", "done") != "done"):
            outcomes[engine] = "error" if item else "missing_report"
        elif not name or not _fresh(directory / Path(name).name, before):
            outcomes[engine] = "missing_report"
        else:
            outcomes[engine] = "completed"
            if engine == "chetameck":
                try:
                    _filter_cheta(directory / Path(name).name, result, item)
                except (ValueError, OSError, KeyError) as exc:
                    outcomes[engine] = "filter_error"
                    log(f"Reference filtering failed ({type(exc).__name__}). Check the original report.")
    if result.get("error") or result.get("status") != "done":
        manifest["errors"]["pipeline"] = "unsuccessful pipeline result"

    xml = directory / "manuscript.xml"
    if outcomes.get("chetameck") == "completed":
        manifest["reference_engine"] = "chetameck"
    if args.ref_engine == "metacheck" and _fresh(xml, before):
        try:
            from run_ref_consistency import run as official
            official(xml, directory)
            manifest["reference_engine"] = "metacheck"
        except Exception as exc:
            fallback = manifest.get("reference_engine", "unavailable")
            log(f"Official reference check failed ({type(exc).__name__}). Reference check: {fallback}.")
    return result


def run(args, engines, hosted):
    directory = Path(args.outdir).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    before = _snapshot(directory)
    local = [e for e in engines if e != "regcheck" and not (e == "metacheck" and hosted)]
    outcomes = {}
    manifest = {
        "run_id": uuid4().hex,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "requested": [e.strip() for e in args.engines.split(",") if e.strip()],
        "effective": ["metacheck_server" if hosted and e == "metacheck" else e for e in engines],
        "outcomes": outcomes,
        "errors": {},
    }
    messages = []

    def log(message):
        line = redact_urls(str(message))
        messages.append(line)
        print(line, flush=True)

    result = {}
    if hosted:
        try:
            path = submit_metacheck_server(args.metacheck_server, args.manuscript, args.outdir)
            result["metacheck_server"] = path
            outcomes["metacheck"] = "completed" if _fresh(Path(path), before) else "missing_report"
        except Exception as exc:
            manifest["errors"]["metacheck"] = type(exc).__name__
            outcomes["metacheck"] = "error"
            log(f"Hosted MetaCheck failed ({type(exc).__name__}).")

    if local:
        try:
            result.update(_local_checks(args, local, directory, before, manifest, log))
        except Exception as exc:
            manifest["errors"]["pipeline"] = type(exc).__name__
            outcomes.update(dict.fromkeys(local, "error"))
            log(f"Local pipeline failed ({type(exc).__name__}).")
            if isinstance(exc, (ImportError, ValueError)):
                log("Check metacheck_dir, config.json and the pipeline environment.")

    if "regcheck" in engines:
        rc_dir = (Path(args.regcheck_outdir) if args.regcheck_outdir else
                  (directory.parent if directory.name.lower() == "metacheck_run" else directory) / "regcheck")
        try:
            import run_regcheck
            previous = _snapshot(rc_dir)
            xml = directory / "manuscript.xml"
            rc = run_regcheck.run(
                args.manuscript, rc_dir, api_key=args.regcheck_api_key, base_url=args.regcheck_url,
                prereg=args.prereg, dimension_set=args.regcheck_dimension_set,
                visibility=args.regcheck_visibility, client=args.regcheck_client,
                max_comparisons=args.regcheck_max, write_html_always=True,
                manuscript_xml=xml if _fresh(xml, before) else None, discover_xml=False, on_log=log,
            )
            result["regcheck"] = rc
            outcomes["regcheck"] = rc["status"]
            if not all(_fresh(rc_dir / f, previous) for f in ("regcheck_report.html", "regcheck_result.json")):
                outcomes["regcheck"] = "missing_report"
        except Exception as exc:
            manifest["errors"]["regcheck"] = type(exc).__name__
            outcomes["regcheck"] = "error"
            result["regcheck"] = {"status": "error", "error": type(exc).__name__}
            log(f"RegCheck failed ({type(exc).__name__}).")

    skips = {"skipped_no_api_key", "no_preregistration"}
    statuses = set(outcomes.values())
    failed = bool(manifest["errors"] or statuses - skips - {"completed"})
    status = "partial" if failed or statuses & skips else "completed"
    if failed and not statuses.intersection({"completed", "partial"}):
        status = "error"
    manifest["status"] = status
    manifest["exit_code"] = int(failed)
    result["manifest"] = manifest
    result["status"] = "done" if status == "completed" else status
    log(f"Run {manifest['run_id']}: {status} {outcomes}")
    history = directory / "_runs"
    history.mkdir(exist_ok=True)
    (history / (manifest["run_id"] + ".json")).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (directory / "_pipeline_result.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    (directory / "_console.log").write_text("\n".join(messages), encoding="utf-8")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
