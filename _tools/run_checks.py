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
  executables, the ReproAI directory, and optional regcheck_api_key) live in
  `config.json` at the repo root (copy `config.example.json`). This script only
  needs `metacheck_dir`; the other paths are used by the other tools and the
  runbook. You can also set the R2_METACHECK_DIR environment variable instead.

Usage (run with the metacheck .venv Python):
    python run_checks.py <manuscript.pdf|docx|html> <outdir>
        [--metacheck-server https://metacheckserve.metacheck.src.surf-hosted.nl]
        [--engines metacheck,chetameck,plagiarism,regcheck]
        [--offline]                     # exclude online (network) modules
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
from pathlib import Path
import _config

# The metacheck source directory (holds `pipeline` / `config`) is machine
# specific. It is read from config.json (or R2_METACHECK_DIR / --metacheck-dir)
# so this repo has no hardcoded paths.
METACHECK_DIR = (
    os.environ.get("R2_METACHECK_DIR")
    or _config.get("metacheck_dir")
    or ""
)
if not METACHECK_DIR:
    print("ERROR: no metacheck source path configured.\n"
          "  Copy config.example.json to config.json and set 'metacheck_dir',\n"
          "  or set the R2_METACHECK_DIR environment variable.", file=sys.stderr)
    sys.exit(2)
if METACHECK_DIR not in sys.path:
    sys.path.insert(0, METACHECK_DIR)
try:
    import pipeline  # noqa: E402
    import config    # noqa: E402
except ImportError as e:
    print(f"ERROR: could not import the metacheck pipeline from {METACHECK_DIR}: {e}",
          file=sys.stderr)
    sys.exit(2)

SERVER_DEFAULT = "https://metacheckserve.metacheck.src.surf-hosted.nl"


def pick_grobid():
    """Return the first reachable GROBID server (fallback list)."""
    for s in config.PUBLIC_GROBID_SERVERS:
        ok, detail = pipeline.check_grobid(s["url"])
        print(f"GROBID {s['id']}: {'OK' if ok else 'DOWN'} ({detail})")
        if ok:
            return s["url"]
    raise RuntimeError("No reachable GROBID server found. Check network / add one.")


def submit_metacheck_server(server, manuscript, outdir, crossref=True):
    """POST the manuscript to the remote metacheck server and save the HTML report."""
    import requests
    name = os.path.basename(manuscript)
    with open(manuscript, "rb") as f:
        r = requests.post(f"{server}/api/report",
                          files={"file": (name, f, "application/pdf")},
                          params={"crossref": "true" if crossref else "false"},
                          timeout=900)
    if r.status_code != 200:
        raise RuntimeError(f"metacheck server {server} returned HTTP {r.status_code}: {r.text[:300]}")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "metacheck_server_report.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(r.text)
    print(f"Remote metacheck report saved to {path} (server {server})")
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manuscript")
    ap.add_argument("outdir")
    ap.add_argument("--grobid", default=None)
    ap.add_argument("--metacheck-server", default=None,
                    help=f"remote metacheck server URL (default none; e.g. {SERVER_DEFAULT}). "
                         "If set, the R metacheck check runs there instead of locally.")
    ap.add_argument("--engines", default="metacheck,chetameck,plagiarism,regcheck")
    ap.add_argument("--offline", action="store_true")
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
    args = ap.parse_args()

    engines = [e.strip() for e in args.engines.split(",") if e.strip()]
    want_regcheck = ("regcheck" in engines) and (not args.no_regcheck) and (not args.offline)
    pipeline_engines = [e for e in engines if e != "regcheck"]
    modules = pipeline.module_list(include_online=not args.offline)

    log = []
    def logf(m):
        log.append(m); print(m, flush=True)

    # --- remote metacheck server (replaces the local R metacheck) -------------
    server_report_path = None
    if args.metacheck_server:
        logf(f"Submitting manuscript to remote metacheck server {args.metacheck_server} ...")
        server_report_path = submit_metacheck_server(args.metacheck_server, args.manuscript, args.outdir)
        pipeline_engines = [e for e in pipeline_engines if e != "metacheck"]
        if not pipeline_engines and not want_regcheck:
            logf("No local engines left to run (metacheck was handled remotely).")
            print("Done.")
            return

    # --- plagiarism options ---------------------------------------------------
    plag_options = None
    if "plagiarism" in pipeline_engines:
        plag_options = {
            "mailto": args.plag_mailto,
            "library_dir": args.plag_library,
            "extra_files": [x.strip() for x in (args.plag_extra or "").split(",") if x.strip()],
        }
        if not args.plag_mailto:
            logf("NOTE: no API email (--plag-mailto) given - OpenAlex will not use its polite pool.")
        if not args.plag_library:
            logf("NOTE: no local-PDF folder (--plag-library) given - no local comparison. "
                 "Ask your host for one if you want the manuscript compared against local PDFs.")

    os.makedirs(args.outdir, exist_ok=True)
    res = {}
    if pipeline_engines:
        grobid = args.grobid or pick_grobid()
        res = pipeline.run_pipeline(
            args.manuscript,
            grobid_url=grobid,
            engines=pipeline_engines,
            modules=modules,
            outdir=args.outdir,
            include_online=not args.offline,
            plag_options=plag_options,
            on_step=lambda n, s, m: logf(f"STEP {n}: {s} - {m}"),
            on_log=logf,
        )

        # --- reference-consistency post-processing (fixes the "word (year)"
        #     false-positive orphan citations reported in issue #1) -------------
        try:
            from filter_ref_consistency import filter_report
            from run_ref_consistency import run as run_official_ref_consistency
        except Exception as e:  # pragma: no cover - defensive
            logf(f"NOTE: could not import reference-consistency post-processing ({e}); skipping.")
            filter_report = run_official_ref_consistency = None

        if filter_report is not None:
            # (B) filter any ChetaMeck report(s): remove naive "word (year)" false
            # positives so non-references are not displayed.
            for rep in sorted(Path(args.outdir).glob("chetameck_report_*.html")):
                try:
                    orig = rep.read_text(encoding="utf-8")
                    new_html, removed, kept = filter_report(orig)
                except Exception as e:
                    logf(f"ref_consistency: could not filter {rep.name}: {e}")
                    continue
                if removed:
                    rep.write_text(new_html, encoding="utf-8")
                    logf(f"ref_consistency: removed {len(removed)} naive false-positive "
                         f"orphan citations from {rep.name} (kept {len(kept)}).")

            # (C) prefer the official metacheck (pytacheck) reference-consistency
            # check, which reads real GROBID <ref> nodes and does not emit the
            # naive "word (year)" pattern.
            if args.ref_engine == "metacheck":
                xml = Path(args.outdir) / "manuscript.xml"
                if xml.exists():
                    try:
                        out = run_official_ref_consistency(xml, args.outdir)
                        logf(f"ref_consistency: official metacheck report written to "
                             f"{Path(out['html']).name}")
                    except ImportError:
                        logf("ref_consistency: official metacheck package not installed; "
                             "using the filtered ChetaMeck report.")
                    except Exception as e:
                        logf(f"ref_consistency: official metacheck run failed ({e}); "
                             "using the filtered ChetaMeck report.")
                else:
                    logf("ref_consistency: no manuscript.xml found; skipping the "
                         "official metacheck run (using the filtered ChetaMeck report).")
    elif server_report_path:
        res["metacheck_server"] = server_report_path

    # --- automatic RegCheck.app comparison (saved separately in regcheck/) ----
    if want_regcheck:
        try:
            import run_regcheck
            out_p = Path(args.outdir).resolve()
            if args.regcheck_outdir:
                rc_outdir = Path(args.regcheck_outdir)
            elif out_p.name.lower() == "metacheck_run":
                rc_outdir = out_p.parent / "regcheck"
            else:
                rc_outdir = out_p / "regcheck"
            xml_cand = out_p / "manuscript.xml"
            res["regcheck"] = run_regcheck.run(
                args.manuscript,
                rc_outdir,
                api_key=args.regcheck_api_key,
                base_url=args.regcheck_url,
                prereg=args.prereg,
                dimension_set=args.regcheck_dimension_set,
                visibility=args.regcheck_visibility,
                client=args.regcheck_client,
                max_comparisons=args.regcheck_max,
                write_html_always=True,
                manuscript_xml=xml_cand if xml_cand.exists() else None,
                on_log=logf,
            )
        except Exception as e:
            logf(f"NOTE: RegCheck.app step failed ({e}); continuing.")
            res["regcheck"] = {"status": "error", "error": str(e)}

    with open(os.path.join(args.outdir, "_pipeline_result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False, default=str)
    with open(os.path.join(args.outdir, "_console.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(log))

    print("\n===== RESULT =====")
    print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
    print("\nDone. Reports (HTML) are in:", args.outdir)
    rc_out = res.get("regcheck")
    if isinstance(rc_out, dict) and rc_out.get("status") == "skipped_no_api_key":
        try:
            import run_regcheck
            print(
                "\n"
                + run_regcheck.format_console_setup_notice(
                    rc_out.get("detected_preregistrations") or [],
                    base_url=rc_out.get("base_url") or run_regcheck.DEFAULT_BASE_URL,
                )
            )
        except Exception:
            pass


if __name__ == "__main__":
    main()
