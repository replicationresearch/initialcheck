# R2 Initial Editorial Check

A repeatable, auditable **initial editorial screen** for submissions to
*Replication Research* (R2), run before a manuscript goes to open peer review.

Each submission is screened across five automated/agentic layers plus a structured
25-item TOP 2025 / R2 editorial checklist:

1. **MetaCheck** (R package / hosted ScienceVerse server) — statistical reporting
   (`statcheck`, exact *p*-values, non-significant *p* framing, marginal-significance
   phrasing, power, ethics detection).
2. **ChetaMeck** (Python reimplementation via GROBID TEI-XML) — reference
   consistency and CrossRef accuracy, RetractionWatch screening, PubPeer reference
   lookup, miscitations, open-practices detection, and URL inventory.
3. **PlagCheck** (licence-free open-corpus similarity check) — searches distinctive
   9-word phrases across Europe PMC and OpenAlex full texts (plus optional local
   PDF folders) and scores 6-word shingle overlap.
4. **RegCheck.app** ([Jamie Cummins et al.](https://github.com/JamieCummins/regcheck)) —
   automatically detects preregistration links/IDs (OSF registrations, attached
   protocol files, AsPredicted PDFs, clinical trial IDs) and submits the manuscript
   to `https://regcheck.app/api/v1/compare` for a dimension-by-dimension
   preregistration-vs.-manuscript comparison (`regcheck_report.html` +
   `regcheck_result.json`).
5. **ReproAI** (`REPRO_STANDARDS.md`) — live execution and/or dual-language
   reimplementation of the authors' data and analytic code, explicitly auditing
   four structural failure modes (raw-to-clean label swaps, semantically wrong
   model specifications, stale artifacts, and method notes on every discrepancy).

The pipeline outputs a populated Word assessment form
(`Initial Checks _ R2 (FILLED).docx`), a structured `Editorial_Assessment.md`,
ready-to-send correspondence templates (`Email_to_authors.txt`: Option A for
pre-review author revisions and Option B for Associate Editor assignment), an
inline-highlighted `ANNOTATED_manuscript.html`, and a single-page `OUTCOMES.html`
landing report published via GitHub Pages.

## Templates & Core Files

- [`TEMPLATE_Initial_Check_Report.html`](TEMPLATE_Initial_Check_Report.html) —
  **standalone, data-free checklist and report template** (with illustrative
  examples across all 5 engines, all 25 checklist rows, RegCheck.app output &
  setup notice, and Option A/B email templates; contains zero real author data).
- [`Initial Checks _ R2 (blank template).docx`](Initial%20Checks%20_%20R2%20(blank%20template).docx) &
  [`Initial Checks _ R2 (blank template).pdf`](Initial%20Checks%20_%20R2%20(blank%20template).pdf) —
  the blank v2.0 25-item editorial form (machine-fillable via `_tools/fill_form.py`).
- [`CHECK_RUNBOOK.md`](CHECK_RUNBOOK.md) — full standard operating procedure.
- [`REPRO_STANDARDS.md`](REPRO_STANDARDS.md) — ReproAI computational audit standards.
- [`AGENTS.md`](AGENTS.md) & [`prompt.txt`](prompt.txt) — instructions and starter
  prompt for a coding agent running the pipeline.
- `_tools/` — reusable Python scripts (`run_checks.py`, `run_regcheck.py`,
  `check_links.py`, `fill_form.py`, `build_outcomes.py`, `annotate_manuscript.py`,
  `build_site.py`, `filter_ref_consistency.py`, `run_ref_consistency.py`) plus
  `findings_template.json` and `NOT_CHECKED.md`.
- `config.example.json` — machine-specific configuration template (copy to
  git-ignored `config.json`).
- `results/<submission-id>/` — one self-contained folder per checked submission.

## Quick Start & RegCheck.app Setup

1. Copy the configuration template:
   ```bash
   cp config.example.json config.json
   ```
   Set `metacheck_dir` (and local `python` / `rscript` paths if needed) in
   `config.json` (git-ignored; never commit credentials).
2. **Configure `RegCheck.app` (strongly recommended):**
   - Sign in at <https://regcheck.app/login>, open **Profile**, and generate an API
     key (`rc_live_...`).
   - Save it in `config.json` under `"regcheck_api_key"` (or export
     `REGCHECK_API_KEY` in your environment). Defaults (`"regcheck_dimension_set":
     "psychology"`, `"regcheck_visibility": "private"`) can be adjusted in
     `config.json` or via CLI flags.
   - **What happens without an API key:** The rest of the pipeline still runs, and
     `_tools/run_regcheck.py` injects a prominent **"RegCheck.app API Key Setup
     Required"** banner into `regcheck_report.html`, `OUTCOMES.html`, the built
     site page, and console output explaining that automated preregistration
     comparison was skipped and how to enable it.
3. Point your coding agent (or run the commands in `CHECK_RUNBOOK.md`) at a
   submission folder or preprint/repository URL. The check writes
   `results/<submission-id>/` and pushes to `main`, triggering `.github/workflows/pages.yml`.

## Browse Live Reports

- **Live archive:** <https://www.replicationresearch.org/initialcheck/>
- **Blank/worked HTML template:** <https://www.replicationresearch.org/initialcheck/TEMPLATE_Initial_Check_Report.html>
- **Per-submission report:** `https://www.replicationresearch.org/initialcheck/<submission-id>/`

## Credits & Related Resources

- **Zenodo archive (citeable form & pipeline):** Müller, M., Röseler, L., &
  Wallrich, L. (2026). *Initial Editorial Assessment Form and Automated Screening
  Pipeline (Replication Research)* (v2.0). Zenodo. <https://doi.org/10.5281/zenodo.17911972>
- **RegCheck.app:** Jamie Cummins et al. — <https://regcheck.app>
  ([source](https://github.com/JamieCummins/regcheck)).
- **MetaCheck:** René Bekkers, Lisa DeBruine, Daniel Lakens et al. —
  <https://github.com/scienceverse/metacheck> (<https://doi.org/10.59350/x5h3c-54450>).
- **ChetaMeck & PlagCheck runner:** <https://github.com/replicationresearch/manuscriptchecker>.
- **R2 Synthetic Data Generator** (for submissions where raw participant data cannot
  be shared publicly): <https://www.replicationresearch.org/synth/>
  ([source](https://github.com/replicationresearch/synth)).
- **TOP 2025 Guidelines:** Grant et al. (2025) — <https://doi.org/10.31222/osf.io/nmfs6_v2>.
- **R2 Journal Description:** Röseler et al. (2025) — <https://doi.org/10.5281/zenodo.17241396>.
- **GROBID** (PDF-to-TEI parsing), **CrossRef**, **RetractionWatch**, **Europe PMC**,
  and **OpenAlex**.

## License

[CC BY 4.0](LICENSE).
